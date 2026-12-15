"""SAGA orquestrada. O estado é gravado a cada passo para poder retomar depois de uma queda."""
import json
import uuid
from datetime import datetime, timezone

from .estoque import SemEstoque
from .pagamento import PagamentoRecusado
from .registro import registrar
from .resiliencia import DisjuntorAberto, com_tentativas

FINAIS = {"CONFIRMADA", "RECUSADA", "REQUER_INTERVENCAO"}


class Queda(Exception):
    """Usada pela demonstração para derrubar o orquestrador no meio da SAGA."""


class Orquestrador:
    def __init__(self, banco, estoque, provedor, disjuntor, prazo_pagamento_s: float = 0.2):
        self.banco, self.estoque, self.provedor, self.disjuntor = banco, estoque, provedor, disjuntor
        self.prazo = prazo_pagamento_s
        self.cair_apos_reserva = False

    def estado(self, pedido_id: str):
        linha = self.banco.db.execute("SELECT estado, dados FROM saga WHERE pedido_id=?", (pedido_id,)).fetchone()
        return (linha[0], json.loads(linha[1])) if linha else (None, None)

    def _gravar(self, pedido_id, estado, dados, evento=None):
        """Estado da SAGA e outbox na mesma transação local."""
        with self.banco.trava, self.banco.db:
            self.banco.db.execute("INSERT OR REPLACE INTO saga VALUES (?,?,?)", (pedido_id, estado, json.dumps(dados)))
            if evento:
                self.banco.db.execute("INSERT INTO outbox (id_evento, pedido_id, corpo) VALUES (?,?,?)",
                                      (evento["idEvento"], pedido_id, json.dumps(evento)))
        registrar(dados["correlacaoId"], "saga", pedido=pedido_id[:8], estado=estado)

    def fechar(self, pedido: dict) -> str:
        """Iniciar duas vezes o mesmo pedido não repete efeitos."""
        pid = pedido["pedidoId"]
        estado, dados = self.estado(pid)
        if estado in FINAIS:
            return estado
        if estado is None:
            estado, dados = "INICIADA", pedido
            self._gravar(pid, estado, dados)

        if estado == "INICIADA":
            try:
                self.estoque.reservar(pid, dados["itens"])
            except SemEstoque as falta:
                return self._encerrar(pid, dados, "RECUSADA", f"sem estoque para {falta}")
            estado = "ESTOQUE_RESERVADO"
            self._gravar(pid, estado, dados)
            if self.cair_apos_reserva:
                raise Queda()

        if estado == "ESTOQUE_RESERVADO":
            try:
                dados["autorizacaoId"] = com_tentativas(
                    lambda: self.disjuntor.chamar(
                        lambda: self.provedor.autorizar(pid, dados["totalCentavos"], self.prazo)),
                    ao_falhar=lambda n, e: registrar(dados["correlacaoId"], "tentativa_falhou", numero=n,
                                                     erro=str(e), disjuntor=self.disjuntor.estado))
            except PagamentoRecusado as recusa:
                return self._compensar(pid, dados, str(recusa), cancelar_pagamento=False)
            except DisjuntorAberto:
                # Se houve tentativa antes de abrir, o resultado é desconhecido: cancelar por segurança.
                return self._compensar(pid, dados, "disjuntor do pagamento aberto", cancelar_pagamento=True)
            except (TimeoutError, ConnectionError):
                return self._compensar(pid, dados, "pagamento sem resposta", cancelar_pagamento=True)
            estado = "PAGAMENTO_AUTORIZADO"
            self._gravar(pid, estado, dados)

        evento = {
            "idEvento": str(uuid.uuid4()), "tipo": "PedidoConfirmado.v1",
            "ocorridoEm": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "correlacaoId": dados["correlacaoId"], "pedidoId": pid, "clienteId": dados["clienteId"],
            "totalCentavos": dados["totalCentavos"], "itens": dados["itens"],
        }
        self._gravar(pid, "CONFIRMADA", dados, evento)
        return "CONFIRMADA"

    def _compensar(self, pid, dados, motivo, cancelar_pagamento):
        dados["motivo"] = motivo
        self._gravar(pid, "COMPENSANDO", dados)
        passos = ([("cancelar_pagamento", lambda: self.provedor.cancelar(pid))] if cancelar_pagamento else []) + \
                 [("liberar_estoque", lambda: self.estoque.liberar(pid))]
        pendentes = []
        for nome, passo in passos:
            try:
                com_tentativas(passo, ao_falhar=lambda n, e: registrar(
                    dados["correlacaoId"], "compensacao_falhou", passo=nome, numero=n, erro=str(e)))
                registrar(dados["correlacaoId"], "compensado", passo=nome)
            except (TimeoutError, ConnectionError):
                pendentes.append(nome)
        if pendentes:
            dados["pendentes"] = pendentes
            return self._encerrar(pid, dados, "REQUER_INTERVENCAO", motivo)
        return self._encerrar(pid, dados, "RECUSADA", motivo)

    def _encerrar(self, pid, dados, estado, motivo):
        dados["motivo"] = motivo
        self._gravar(pid, estado, dados)
        return estado

    def retomar_pendentes(self) -> list[str]:
        """Chamado na partida: retoma SAGAs interrompidas."""
        linhas = self.banco.db.execute(
            "SELECT dados FROM saga WHERE estado IN ('INICIADA','ESTOQUE_RESERVADO','PAGAMENTO_AUTORIZADO')"
        ).fetchall()
        return [self.fechar(json.loads(d)) for (d,) in linhas]
