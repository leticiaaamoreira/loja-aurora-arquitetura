"""Gera a miniatura de uma foto de produto. Evento: fila SQS com a notificação do S3."""
import io
import json
import os
from urllib.parse import unquote_plus

import boto3
from PIL import Image

LADO_MAXIMO = int(os.getenv("LADO_MAXIMO", "200"))


def chaves_do_evento(evento: dict):
    for registro in evento["Records"]:                       # registros do SQS
        for s3 in json.loads(registro["body"])["Records"]:   # notificação do S3 dentro do corpo
            yield s3["s3"]["bucket"]["name"], unquote_plus(s3["s3"]["object"]["key"])


def processar(evento: dict, lado: int) -> list[str]:
    s3 = boto3.client("s3")
    geradas = []
    for bucket, chave in chaves_do_evento(evento):
        original = s3.get_object(Bucket=bucket, Key=chave)["Body"].read()
        imagem = Image.open(io.BytesIO(original)).convert("RGB")  # arquivo inválido falha aqui
        imagem.thumbnail((lado, lado))
        saida = io.BytesIO()
        imagem.save(saida, "JPEG", quality=85)
        destino = "miniaturas/" + chave.removeprefix("originais/").rsplit(".", 1)[0] + ".jpg"
        # Mesmo nome de destino: reprocessar sobrescreve, não duplica.
        s3.put_object(Bucket=bucket, Key=destino, Body=saida.getvalue(), ContentType="image/jpeg")
        print(json.dumps({"evento": "miniatura_gerada", "origem": chave, "destino": destino,
                          "tamanho": imagem.size}))
        geradas.append(destino)
    return geradas


def lambda_handler(evento, contexto):
    return processar(evento, LADO_MAXIMO)
