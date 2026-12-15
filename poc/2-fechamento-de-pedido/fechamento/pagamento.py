"""Porta de pagamento e simulador do provedor. O backend só guarda o identificador da autorização."""
import time


class PagamentoRecusado(Exception):
    pass


class ProvedorSimulado:
    """Modos: ok, recusar, lento (autoriza, mas a resposta não chega a tempo)."""

    def __init__(self):
        self.modo = "ok"
        self.autorizacoes: dict[str, str] = {}  # chave de idempotência -> situação
        self.chamadas = 0

    def autorizar(self, chave: str, valor_centavos: int, prazo_s: float) -> str:
        self.chamadas += 1
        if self.modo == "recusar":
            raise PagamentoRecusado("cartão recusado pelo emissor")
        self.autorizacoes.setdefault(chave, "ativa")
        if self.modo == "lento":
            time.sleep(prazo_s)
            raise TimeoutError(f"sem resposta em {prazo_s}s")
        return f"aut-{chave[:8]}"

    def cancelar(self, chave: str) -> None:
        """Idempotente: cancelar o que não existe também é sucesso."""
        if chave in self.autorizacoes:
            self.autorizacoes[chave] = "cancelada"

    def ativas(self) -> int:
        return sum(1 for s in self.autorizacoes.values() if s == "ativa")
