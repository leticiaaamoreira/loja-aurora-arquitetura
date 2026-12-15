import json
import sqlite3
import threading
from dataclasses import asdict

from ..dominio.pedido import Item, Pedido, Produto

CATALOGO_INICIAL = [
    ("PANELA-24", "Panela antiaderente 24 cm", 8990),
    ("LIQ-900", "Liquidificador 900 W", 15990),
    ("POTE-KIT5", "Kit com 5 potes", 4990),
]


class RepositorioSqlite:
    def __init__(self, caminho: str = ":memory:"):
        self.db = sqlite3.connect(caminho, check_same_thread=False)
        self.trava = threading.Lock()
        with self.db:
            self.db.executescript(
                """
                CREATE TABLE IF NOT EXISTS produto (sku TEXT PRIMARY KEY, nome TEXT, preco INTEGER);
                CREATE TABLE IF NOT EXISTS pedido (id TEXT PRIMARY KEY, cliente_id TEXT, doc TEXT);
                CREATE TABLE IF NOT EXISTS idempotencia (
                    cliente_id TEXT, chave TEXT, impressao TEXT, pedido_id TEXT,
                    PRIMARY KEY (cliente_id, chave));
                """
            )
            self.db.executemany("INSERT OR IGNORE INTO produto VALUES (?,?,?)", CATALOGO_INICIAL)

    def catalogo(self):
        with self.trava:
            linhas = self.db.execute("SELECT sku, nome, preco FROM produto").fetchall()
        return {sku: Produto(sku, nome, preco) for sku, nome, preco in linhas}

    def salvar_com_chave(self, pedido, chave, impressao):
        """Pedido e chave entram na mesma transação; a chave primária decide a corrida."""
        with self.trava:
            try:
                with self.db:
                    self.db.execute("INSERT INTO idempotencia VALUES (?,?,?,?)",
                                    (pedido.cliente_id, chave, impressao, pedido.id))
                    self.db.execute("INSERT INTO pedido VALUES (?,?,?)",
                                    (pedido.id, pedido.cliente_id, json.dumps(asdict(pedido))))
                return pedido, impressao
            except sqlite3.IntegrityError:
                pass
        return self.por_chave(pedido.cliente_id, chave)

    def por_chave(self, cliente_id, chave):
        with self.trava:
            linha = self.db.execute(
                "SELECT pedido_id, impressao FROM idempotencia WHERE cliente_id=? AND chave=?",
                (cliente_id, chave)).fetchone()
        return (self.obter(linha[0]), linha[1]) if linha else None

    def obter(self, pedido_id):
        with self.trava:
            linha = self.db.execute("SELECT doc FROM pedido WHERE id=?", (pedido_id,)).fetchone()
        return self._ler(linha[0]) if linha else None

    def listar(self, cliente_id, limite):
        with self.trava:
            linhas = self.db.execute(
                "SELECT doc FROM pedido WHERE cliente_id=? ORDER BY rowid DESC LIMIT ?",
                (cliente_id, limite)).fetchall()
        return [self._ler(doc) for (doc,) in linhas]

    def atualizar(self, pedido):
        with self.trava, self.db:
            self.db.execute("UPDATE pedido SET doc=? WHERE id=?", (json.dumps(asdict(pedido)), pedido.id))

    @staticmethod
    def _ler(doc):
        dados = json.loads(doc)
        dados["itens"] = [Item(**i) for i in dados["itens"]]
        return Pedido(**dados)
