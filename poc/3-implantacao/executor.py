"""Faz o papel do mapeamento SQS -> Lambda: entrega, apaga no sucesso, deixa voltar na falha.

O Moto só executa o código de uma Lambda dentro de um contêiner com a imagem da AWS.
Para rodar sem Docker, o handler é chamado neste processo, com a versão e a configuração do alias.
"""
import json

from funcao.handler import processar
from infra import configuracao_em_producao


def drenar(sqs, funcoes, fila: str) -> None:
    vazias = 0
    while vazias < 2:
        mensagens = sqs.receive_message(QueueUrl=fila, MaxNumberOfMessages=1, VisibilityTimeout=0,
                                        AttributeNames=["ApproximateReceiveCount"]).get("Messages", [])
        vazias = 0 if mensagens else vazias + 1
        for m in mensagens:
            if "Records" not in json.loads(m["Body"]):  # evento de teste que o S3 envia ao configurar
                sqs.delete_message(QueueUrl=fila, ReceiptHandle=m["ReceiptHandle"])
                continue
            versao, lado = configuracao_em_producao(funcoes)
            try:
                processar({"Records": [{"body": m["Body"]}]}, lado)
            except Exception as erro:
                print(json.dumps({"evento": "falha", "versao": versao,
                                  "recebimento": m["Attributes"]["ApproximateReceiveCount"],
                                  "erro": type(erro).__name__}))
                continue
            sqs.delete_message(QueueUrl=fila, ReceiptHandle=m["ReceiptHandle"])
