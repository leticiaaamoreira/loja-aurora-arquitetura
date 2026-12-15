"""Liga as peças. Usado pela demonstração e pelos testes."""
import sys
from pathlib import Path
from types import SimpleNamespace

from .banco import Banco
from .consumidores import Consumidor
from .estoque import Estoque
from .mensageria import Mensageria
from .pagamento import ProvedorSimulado
from .resiliencia import Disjuntor
from .saga import Orquestrador

# A regra de pedido é a mesma da POC 1.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "1-api-de-pedidos"))
from pedidos.aplicacao.servicos import ServicoDePedidos  # noqa: E402
from pedidos.infraestrutura.repositorio_sqlite import RepositorioSqlite  # noqa: E402


def montar(saldos=None):
    banco = Banco()
    estoque = Estoque(banco, saldos or {"PANELA-24": 10, "POTE-KIT5": 10, "LIQ-900": 10})
    provedor = ProvedorSimulado()
    disjuntor = Disjuntor("pagamento", limite_falhas=3, espera_s=0.5)
    mensageria = Mensageria()
    return SimpleNamespace(
        banco=banco, estoque=estoque, provedor=provedor, disjuntor=disjuntor, mensageria=mensageria,
        saga=Orquestrador(banco, estoque, provedor, disjuntor),
        pedidos=ServicoDePedidos(RepositorioSqlite()),
        nota=Consumidor("nota-fiscal", mensageria), aviso=Consumidor("notificacoes", mensageria))


def novo_pedido(s, chave: str, itens=(("PANELA-24", 1),), correlacao=None) -> dict:
    pedido, _ = s.pedidos.criar("cliente-ana", chave, list(itens))
    return {"pedidoId": pedido.id, "clienteId": pedido.cliente_id, "totalCentavos": pedido.total_centavos,
            "correlacaoId": correlacao or f"corr-{chave}",
            "itens": [{"sku": i.sku, "quantidade": i.quantidade,
                       "precoUnitarioCentavos": i.preco_unitario_centavos} for i in pedido.itens]}
