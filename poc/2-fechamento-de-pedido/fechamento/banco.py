"""Um único banco SQLite representa o banco do núcleo de vendas (esquemas separados por prefixo)."""
import sqlite3
import threading


class Banco:
    def __init__(self, caminho: str = ":memory:"):
        self.db = sqlite3.connect(caminho, check_same_thread=False)
        self.trava = threading.RLock()
        with self.db:
            self.db.executescript(
                """
                CREATE TABLE IF NOT EXISTS estoque (sku TEXT PRIMARY KEY, disponivel INTEGER NOT NULL CHECK (disponivel >= 0));
                CREATE TABLE IF NOT EXISTS estoque_reserva (pedido_id TEXT, sku TEXT, quantidade INTEGER,
                    PRIMARY KEY (pedido_id, sku));
                CREATE TABLE IF NOT EXISTS saga (pedido_id TEXT PRIMARY KEY, estado TEXT, dados TEXT);
                CREATE TABLE IF NOT EXISTS outbox (id_evento TEXT PRIMARY KEY, pedido_id TEXT, corpo TEXT,
                    publicado INTEGER DEFAULT 0);
                """
            )
