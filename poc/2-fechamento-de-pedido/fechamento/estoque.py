"""Reserva atômica: a condição está no próprio UPDATE, então não há leitura seguida de escrita."""


class SemEstoque(Exception):
    pass


class Estoque:
    def __init__(self, banco, saldos: dict[str, int] | None = None):
        self.banco = banco
        self.falhar_liberacao = False
        with banco.trava, banco.db:
            for sku, qtd in (saldos or {}).items():
                banco.db.execute("INSERT OR REPLACE INTO estoque VALUES (?,?)", (sku, qtd))

    def disponivel(self, sku: str) -> int:
        return self.banco.db.execute("SELECT disponivel FROM estoque WHERE sku=?", (sku,)).fetchone()[0]

    def reservar(self, pedido_id: str, itens: list[dict]) -> None:
        """Idempotente por pedido. Ou reserva todos os itens, ou nenhum."""
        with self.banco.trava, self.banco.db:
            if self.banco.db.execute("SELECT 1 FROM estoque_reserva WHERE pedido_id=?", (pedido_id,)).fetchone():
                return
            for item in itens:
                alterados = self.banco.db.execute(
                    "UPDATE estoque SET disponivel = disponivel - ? WHERE sku=? AND disponivel >= ?",
                    (item["quantidade"], item["sku"], item["quantidade"])).rowcount
                if not alterados:
                    raise SemEstoque(item["sku"])  # o 'with' desfaz a transação inteira
                self.banco.db.execute("INSERT INTO estoque_reserva VALUES (?,?,?)",
                                      (pedido_id, item["sku"], item["quantidade"]))

    def liberar(self, pedido_id: str) -> None:
        if self.falhar_liberacao:
            raise ConnectionError("estoque indisponível")
        with self.banco.trava, self.banco.db:
            for sku, qtd in self.banco.db.execute(
                    "SELECT sku, quantidade FROM estoque_reserva WHERE pedido_id=?", (pedido_id,)).fetchall():
                self.banco.db.execute("UPDATE estoque SET disponivel = disponivel + ? WHERE sku=?", (qtd, sku))
            self.banco.db.execute("DELETE FROM estoque_reserva WHERE pedido_id=?", (pedido_id,))
