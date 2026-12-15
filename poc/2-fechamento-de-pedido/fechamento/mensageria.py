"""Topologia SNS FIFO -> filas SQS FIFO, cada uma com sua DLQ. Executa sobre o Moto."""
import json

import boto3

CONSUMIDORES = ("nota-fiscal", "notificacoes")
MAXIMO_RECEBIMENTOS = 3


class Mensageria:
    def __init__(self, regiao: str = "sa-east-1"):
        self.sns = boto3.client("sns", region_name=regiao)
        self.sqs = boto3.client("sqs", region_name=regiao)
        self.disponivel = True
        self.topico = self.sns.create_topic(Name="pedidos.fifo", Attributes={"FifoTopic": "true"})["TopicArn"]
        self.filas, self.dlqs = {}, {}
        for nome in CONSUMIDORES:
            dlq = self._fila(f"{nome}-dlq.fifo", {})
            self.dlqs[nome] = dlq
            self.filas[nome] = self._fila(f"{nome}.fifo", {"RedrivePolicy": json.dumps(
                {"deadLetterTargetArn": self._arn(dlq), "maxReceiveCount": MAXIMO_RECEBIMENTOS})})
            self.sns.subscribe(TopicArn=self.topico, Protocol="sqs", Endpoint=self._arn(self.filas[nome]),
                               Attributes={"RawMessageDelivery": "true"})

    def _fila(self, nome, extras):
        return self.sqs.create_queue(QueueName=nome, Attributes={"FifoQueue": "true", **extras})["QueueUrl"]

    def _arn(self, url):
        return self.sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]

    def publicar(self, corpo: str, grupo: str, deduplicacao: str) -> None:
        if not self.disponivel:
            raise ConnectionError("broker indisponível")
        self.sns.publish(TopicArn=self.topico, Message=corpo, MessageGroupId=grupo,
                         MessageDeduplicationId=deduplicacao)

    def profundidade(self, url: str) -> int:
        atributos = self.sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["ApproximateNumberOfMessages"])
        return int(atributos["Attributes"]["ApproximateNumberOfMessages"])


def publicar_outbox(banco, mensageria) -> int:
    """Relê o que ficou por publicar. Pode publicar de novo após uma queda: o consumidor deduplica."""
    enviados = 0
    for id_evento, pedido_id, corpo in banco.db.execute(
            "SELECT id_evento, pedido_id, corpo FROM outbox WHERE publicado=0").fetchall():
        try:
            mensageria.publicar(corpo, grupo=pedido_id, deduplicacao=id_evento)
        except ConnectionError:
            break
        with banco.trava, banco.db:
            banco.db.execute("UPDATE outbox SET publicado=1 WHERE id_evento=?", (id_evento,))
        enviados += 1
    return enviados
