"""Executa os cenários da POC 2. Uso: python demo.py"""
import json
import os
import threading
import uuid

os.environ.setdefault("AWS_ACCESS_KEY_ID", "teste")      # valores falsos exigidos pelo boto3
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "teste")

from moto import mock_aws  # noqa: E402

from fechamento.mensageria import publicar_outbox  # noqa: E402
from fechamento.montagem import montar, novo_pedido  # noqa: E402
from fechamento.saga import Queda  # noqa: E402
from fechamento.transportadora import CotacaoDeFrete, TransportadoraSimulada  # noqa: E402


def titulo(texto):
    print(f"\n=== {texto} ===")


def conferir(descricao, condicao):
    print(f"  [{'OK' if condicao else 'FALHOU'}] {descricao}")
    assert condicao, descricao


def entregar(s):
    publicar_outbox(s.banco, s.mensageria)
    s.nota.consumir()
    s.aviso.consumir()


@mock_aws
def main():
    titulo("1. Caminho feliz: pedido -> estoque -> pagamento -> evento -> nota fiscal")
    s = montar()
    p = novo_pedido(s, "feliz-0001", [("PANELA-24", 1), ("POTE-KIT5", 2)], "demo-correlacao-0001")
    conferir("SAGA confirmada", s.saga.fechar(p) == "CONFIRMADA")
    entregar(s)
    conferir("uma nota fiscal e uma notificação", s.nota.efeitos(p["pedidoId"]) == 1 == s.aviso.efeitos(p["pedidoId"]))

    titulo("2. Clique duplo: SAGA iniciada duas vezes para o mesmo pedido")
    chamadas = s.provedor.chamadas
    s.saga.fechar(p)
    conferir("nenhuma nova autorização de pagamento", s.provedor.chamadas == chamadas)

    titulo("3. Pagamento recusado: estoque liberado")
    s = montar()
    s.provedor.modo = "recusar"
    antes = s.estoque.disponivel("PANELA-24")
    p = novo_pedido(s, "recusa-0001")
    conferir("SAGA recusada", s.saga.fechar(p) == "RECUSADA")
    print(f"  estoque PANELA-24: antes={antes} depois={s.estoque.disponivel('PANELA-24')}")
    conferir("estoque voltou ao valor inicial", s.estoque.disponivel("PANELA-24") == antes)

    titulo("4. Provedor lento: prazo, nova tentativa e disjuntor aberto")
    s = montar()
    s.provedor.modo = "lento"
    conferir("primeiro pedido recusado após 3 tentativas", s.saga.fechar(novo_pedido(s, "lento-0001")) == "RECUSADA")
    conferir("disjuntor aberto", s.disjuntor.estado == "aberto")
    conferir("autorização de resultado desconhecido foi cancelada", s.provedor.ativas() == 0)
    chamadas = s.provedor.chamadas
    p = novo_pedido(s, "lento-0002")
    s.saga.fechar(p)
    print(f"  motivo: {s.saga.estado(p['pedidoId'])[1]['motivo']}")
    conferir("com o disjuntor aberto o provedor não é chamado", s.provedor.chamadas == chamadas)
    threading.Event().wait(0.6)
    s.provedor.modo = "ok"
    print(f"  após a espera: disjuntor {s.disjuntor.estado}")
    conferir("chamada de teste confirma o pedido", s.saga.fechar(novo_pedido(s, "lento-0003")) == "CONFIRMADA")
    conferir("disjuntor fechado", s.disjuntor.estado == "fechado")

    titulo("5. Compensação falha: requer_intervencao")
    s = montar()
    s.provedor.modo = "recusar"
    s.estoque.falhar_liberacao = True
    p = novo_pedido(s, "intervir-0001")
    conferir("estado REQUER_INTERVENCAO", s.saga.fechar(p) == "REQUER_INTERVENCAO")
    print(f"  passos pendentes: {s.saga.estado(p['pedidoId'])[1]['pendentes']}")

    titulo("6. Mensagem repetida: uma só nota fiscal")
    s = montar()
    p = novo_pedido(s, "repetida-0001")
    s.saga.fechar(p)
    publicar_outbox(s.banco, s.mensageria)
    corpo = s.banco.db.execute("SELECT corpo FROM outbox").fetchone()[0]
    # Outro MessageDeduplicationId simula a reentrega fora da janela de deduplicação do broker.
    s.mensageria.publicar(corpo, grupo=p["pedidoId"], deduplicacao=str(uuid.uuid4()))
    print(f"  mensagens na fila de nota fiscal: {s.mensageria.profundidade(s.mensageria.filas['nota-fiscal'])}")
    s.nota.consumir()
    conferir("uma só nota fiscal", s.nota.efeitos(p["pedidoId"]) == 1)

    titulo("7. Mensagem inválida vai para a DLQ")
    ruim = {"idEvento": str(uuid.uuid4()), "tipo": "PedidoConfirmado.v1", "pedidoId": "sem-os-demais-campos"}
    s.mensageria.publicar(json.dumps(ruim), grupo="ruim", deduplicacao=ruim["idEvento"])
    s.nota.consumir()
    dlq = s.mensageria.dlqs["nota-fiscal"]
    print(f"  fila principal: {s.mensageria.profundidade(s.mensageria.filas['nota-fiscal'])} | "
          f"DLQ: {s.mensageria.profundidade(dlq)}")
    conferir("mensagem na DLQ", s.mensageria.profundidade(dlq) == 1)

    titulo("8. Broker fora do ar: o evento fica na outbox")
    s = montar()
    p = novo_pedido(s, "outbox-0001")
    s.mensageria.disponivel = False
    s.saga.fechar(p)
    conferir("nada publicado", publicar_outbox(s.banco, s.mensageria) == 0)
    s.mensageria.disponivel = True
    conferir("publicado quando o broker voltou", publicar_outbox(s.banco, s.mensageria) == 1)

    titulo("9. Orquestrador cai depois de reservar o estoque e retoma")
    s = montar()
    s.saga.cair_apos_reserva = True
    p = novo_pedido(s, "queda-0001")
    try:
        s.saga.fechar(p)
    except Queda:
        print("  processo derrubado")
    s.saga.cair_apos_reserva = False
    conferir("SAGA retomada e confirmada", s.saga.retomar_pendentes() == ["CONFIRMADA"])
    conferir("estoque reservado uma única vez", s.estoque.disponivel("PANELA-24") == 9)

    titulo("10. 20 compradores simultâneos para 5 unidades")
    s = montar({"PANELA-24": 5})
    reservas, faltas = [], []

    def comprar(n):
        try:
            s.estoque.reservar(f"p{n}", [{"sku": "PANELA-24", "quantidade": 1}])
            reservas.append(n)
        except Exception as e:
            faltas.append(type(e).__name__)

    fios = [threading.Thread(target=comprar, args=(n,)) for n in range(20)]
    [f.start() for f in fios]
    [f.join() for f in fios]
    print(f"  reservas={len(reservas)} sem_estoque={faltas.count('SemEstoque')} "
          f"saldo={s.estoque.disponivel('PANELA-24')}")
    conferir("nenhuma venda além do saldo", len(reservas) == 5 and faltas.count("SemEstoque") == 15)

    titulo("11. Transportadora fora do ar: a compra continua")
    transportadora = TransportadoraSimulada()
    frete = CotacaoDeFrete(transportadora)
    print(f"  normal: {frete.cotar([])}")
    transportadora.fora = True
    for _ in range(3):
        print(f"  fora: {frete.cotar([])} disjuntor={frete.disjuntor.estado}")


if __name__ == "__main__":
    main()
