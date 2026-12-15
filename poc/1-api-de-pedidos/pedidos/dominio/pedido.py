"""Regras de pedido. Esta camada não importa HTTP, banco nem framework."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import uuid

MAXIMO_ITENS = 50
MAXIMO_POR_ITEM = 20
CANCELAVEIS = {"recebido", "confirmado"}


class RegraDePedido(Exception):
    def __init__(self, codigo: str, detalhe: str):
        super().__init__(detalhe)
        self.codigo, self.detalhe = codigo, detalhe


@dataclass(frozen=True)
class Produto:
    sku: str
    nome: str
    preco_centavos: int


@dataclass(frozen=True)
class Item:
    sku: str
    quantidade: int
    preco_unitario_centavos: int


@dataclass
class Pedido:
    cliente_id: str
    itens: list[Item]
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "recebido"
    criado_em: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))

    @property
    def total_centavos(self) -> int:
        return sum(i.quantidade * i.preco_unitario_centavos for i in self.itens)

    @classmethod
    def criar(cls, cliente_id: str, solicitados: list[tuple[str, int]], catalogo: dict[str, Produto]) -> "Pedido":
        """O preço vem do catálogo; o cliente nunca informa preço."""
        if not solicitados:
            raise RegraDePedido("pedido_sem_itens", "O pedido precisa de ao menos um item.")
        if len(solicitados) > MAXIMO_ITENS:
            raise RegraDePedido("itens_demais", f"O pedido aceita até {MAXIMO_ITENS} itens.")
        skus = [sku for sku, _ in solicitados]
        if len(skus) != len(set(skus)):
            raise RegraDePedido("item_repetido", "Cada SKU deve aparecer uma única vez.")
        itens = []
        for sku, qtd in solicitados:
            if sku not in catalogo:
                raise RegraDePedido("sku_desconhecido", f"SKU {sku} não existe no catálogo.")
            if not 1 <= qtd <= MAXIMO_POR_ITEM:
                raise RegraDePedido("quantidade_invalida", f"Quantidade deve ficar entre 1 e {MAXIMO_POR_ITEM}.")
            itens.append(Item(sku, qtd, catalogo[sku].preco_centavos))
        return cls(cliente_id=cliente_id, itens=itens)

    def cancelar(self) -> None:
        if self.status not in CANCELAVEIS:
            raise RegraDePedido("pedido_nao_cancelavel", f"Pedido no estado '{self.status}' não pode ser cancelado.")
        self.status = "cancelado"
