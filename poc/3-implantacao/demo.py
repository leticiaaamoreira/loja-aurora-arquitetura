"""Uso: python demo.py"""
import io
import json
import os

os.environ.setdefault("AWS_ACCESS_KEY_ID", "teste")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "teste")
os.environ.setdefault("AWS_DEFAULT_REGION", "sa-east-1")

from moto import mock_aws  # noqa: E402
from PIL import Image  # noqa: E402

import infra  # noqa: E402
from executor import drenar  # noqa: E402


def foto(largura=1200, altura=900) -> bytes:
    saida = io.BytesIO()
    Image.new("RGB", (largura, altura), (200, 60, 40)).save(saida, "PNG")
    return saida.getvalue()


def profundidade(sqs, url):
    return int(sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["ApproximateNumberOfMessages"])
               ["Attributes"]["ApproximateNumberOfMessages"])


def miniatura(s3, chave):
    corpo = s3.get_object(Bucket=infra.BUCKET, Key=chave)["Body"].read()
    return Image.open(io.BytesIO(corpo)).size


def main():
    with mock_aws(config={"lambda": {"use_docker": False}}):
        s3, sqs, funcoes, fila, dlq = infra.criar()
        print("=== Infraestrutura criada por código: bucket, fila, DLQ, notificação, função ===")
        v1 = infra.publicar_versao(funcoes, 200)
        infra.apontar_producao(funcoes, v1)

        print(f"\n=== 1. Foto enviada: miniatura gerada (alias producao -> versão {v1}) ===")
        s3.put_object(Bucket=infra.BUCKET, Key="originais/panela-24.png", Body=foto())
        drenar(sqs, funcoes, fila)
        print(f"miniaturas/panela-24.jpg: {miniatura(s3, 'miniaturas/panela-24.jpg')}")

        print("\n=== 2. Arquivo inválido: 3 tentativas e DLQ ===")
        s3.put_object(Bucket=infra.BUCKET, Key="originais/corrompida.png", Body=b"isto nao e uma imagem")
        drenar(sqs, funcoes, fila)
        print(f"fila: {profundidade(sqs, fila)} | DLQ: {profundidade(sqs, dlq)}")
        morta = sqs.receive_message(QueueUrl=dlq, VisibilityTimeout=0)["Messages"][0]
        print("objeto na DLQ:", json.loads(morta["Body"])["Records"][0]["s3"]["object"]["key"])
        assert profundidade(sqs, dlq) == 1

        print("\n=== 3. Rollout: nova versão com miniatura de 400 px ===")
        v2 = infra.publicar_versao(funcoes, 400)
        infra.apontar_producao(funcoes, v2)
        s3.put_object(Bucket=infra.BUCKET, Key="originais/liquidificador.png", Body=foto())
        drenar(sqs, funcoes, fila)
        print(f"alias producao -> {infra.configuracao_em_producao(funcoes)[0]} | "
              f"tamanho: {miniatura(s3, 'miniaturas/liquidificador.jpg')}")

        print("\n=== 4. Rollback: alias volta à versão anterior ===")
        infra.apontar_producao(funcoes, v1)
        s3.put_object(Bucket=infra.BUCKET, Key="originais/liquidificador.png", Body=foto())
        drenar(sqs, funcoes, fila)
        print(f"alias producao -> {infra.configuracao_em_producao(funcoes)[0]} | "
              f"tamanho: {miniatura(s3, 'miniaturas/liquidificador.jpg')}")
        assert miniatura(s3, "miniaturas/liquidificador.jpg") == (200, 150)


if __name__ == "__main__":
    main()
