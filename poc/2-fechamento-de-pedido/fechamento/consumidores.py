"""Consumidores idempotentes: inbox e efeito na mesma transação."""
import json
import sqlite3
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker

from .registro import registrar

ARQUIVO = Path(__file__).resolve().parents[3] / "docs" / "pedido-confirmado.yaml"
ESQUEMA = yaml.safe_load(ARQUIVO.read_text(encoding="utf-8"))["components"]["schemas"]["PedidoConfirmadoV1"]
VALIDADOR = Draft202012Validator(ESQUEMA, format_checker=FormatChecker())


class Consumidor:
    """Cada consumidor tem o próprio banco."""

    def __init__(self, nome: str, mensageria):
        self.nome, self.mensageria = nome, mensageria
        self.db = sqlite3.connect(":memory:")
        self.db.executescript(
            "CREATE TABLE inbox (id_evento TEXT PRIMARY KEY);"
            "CREATE TABLE efeito (pedido_id TEXT PRIMARY KEY, descricao TEXT);")

    def processar(self, corpo: str) -> None:
        evento = json.loads(corpo)
        VALIDADOR.validate(evento)
        try:
            with self.db:
                self.db.execute("INSERT INTO inbox VALUES (?)", (evento["idEvento"],))
                self.db.execute("INSERT INTO efeito VALUES (?,?)", (evento["pedidoId"], self.descrever(evento)))
            registrar(evento["correlacaoId"], f"{self.nome}: efeito executado", pedido=evento["pedidoId"][:8])
        except sqlite3.IntegrityError:
            registrar(evento["correlacaoId"], f"{self.nome}: duplicata ignorada", pedido=evento["pedidoId"][:8])

    def descrever(self, evento) -> str:
        return f"{self.nome} de {evento['totalCentavos']} centavos"

    def consumir(self) -> None:
        """Apaga só o que processou. O resto volta e, na 3ª falha, vai para a DLQ."""
        sqs, url = self.mensageria.sqs, self.mensageria.filas[self.nome]
        vazias = 0
        while vazias < 2:
            lote = sqs.receive_message(QueueUrl=url, MaxNumberOfMessages=10, VisibilityTimeout=0,
                                       AttributeNames=["ApproximateReceiveCount"]).get("Messages", [])
            vazias = 0 if lote else vazias + 1
            for mensagem in lote:
                try:
                    self.processar(mensagem["Body"])
                except Exception as erro:  # qualquer falha devolve a mensagem à fila
                    registrar("-", f"{self.nome}: falha",
                              recebimento=mensagem["Attributes"]["ApproximateReceiveCount"],
                              erro=str(erro).splitlines()[0][:80])
                    continue
                sqs.delete_message(QueueUrl=url, ReceiptHandle=mensagem["ReceiptHandle"])

    def efeitos(self, pedido_id: str) -> int:
        return self.db.execute("SELECT COUNT(*) FROM efeito WHERE pedido_id=?", (pedido_id,)).fetchone()[0]
