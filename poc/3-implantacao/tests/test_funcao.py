import os
import sys
from pathlib import Path

from moto import mock_aws

os.environ.setdefault("AWS_ACCESS_KEY_ID", "teste")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "teste")
os.environ.setdefault("AWS_DEFAULT_REGION", "sa-east-1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import demo  # noqa: E402
import infra  # noqa: E402
from executor import drenar  # noqa: E402


def test_reprocessar_nao_duplica_miniatura():
    with mock_aws(config={"lambda": {"use_docker": False}}):
        s3, sqs, funcoes, fila, _ = infra.criar()
        infra.apontar_producao(funcoes, infra.publicar_versao(funcoes, 200))
        for _ in range(2):
            s3.put_object(Bucket=infra.BUCKET, Key="originais/a.png", Body=demo.foto())
        drenar(sqs, funcoes, fila)
        assert s3.list_objects_v2(Bucket=infra.BUCKET, Prefix="miniaturas/")["KeyCount"] == 1
