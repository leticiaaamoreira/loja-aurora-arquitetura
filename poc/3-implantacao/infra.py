"""Cria a infraestrutura da POC por código, sobre o Moto."""
import io
import json
import zipfile
from pathlib import Path

import boto3

REGIAO = "sa-east-1"
BUCKET = "loja-aurora-catalogo-poc"
FUNCAO = "gerar-miniatura"
MAXIMO_RECEBIMENTOS = 3


def pacote() -> bytes:
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as arquivo:
        arquivo.write(Path(__file__).parent / "funcao" / "handler.py", "handler.py")
    return memoria.getvalue()


def criar():
    s3 = boto3.client("s3", region_name=REGIAO)
    sqs = boto3.client("sqs", region_name=REGIAO)
    s3.create_bucket(Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": REGIAO})

    def arn(url):
        return sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]

    dlq = sqs.create_queue(QueueName="miniaturas-dlq")["QueueUrl"]
    fila = sqs.create_queue(QueueName="miniaturas", Attributes={"RedrivePolicy": json.dumps(
        {"deadLetterTargetArn": arn(dlq), "maxReceiveCount": MAXIMO_RECEBIMENTOS})})["QueueUrl"]
    s3.put_bucket_notification_configuration(Bucket=BUCKET, NotificationConfiguration={"QueueConfigurations": [{
        "QueueArn": arn(fila), "Events": ["s3:ObjectCreated:*"],
        "Filter": {"Key": {"FilterRules": [{"Name": "prefix", "Value": "originais/"}]}}}]})

    iam = boto3.client("iam", region_name=REGIAO)
    papel = iam.create_role(RoleName="miniatura-exec", AssumeRolePolicyDocument=json.dumps({
        "Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "sts:AssumeRole",
                                                "Principal": {"Service": "lambda.amazonaws.com"}}]}))["Role"]["Arn"]
    funcoes = boto3.client("lambda", region_name=REGIAO)
    funcoes.create_function(FunctionName=FUNCAO, Runtime="python3.13", Role=papel, Handler="handler.lambda_handler",
                            Code={"ZipFile": pacote()}, Environment={"Variables": {"LADO_MAXIMO": "200"}})
    return s3, sqs, funcoes, fila, dlq


def publicar_versao(funcoes, lado: int) -> str:
    """Versão imutável: código mais configuração."""
    funcoes.update_function_configuration(FunctionName=FUNCAO, Environment={"Variables": {"LADO_MAXIMO": str(lado)}})
    return funcoes.publish_version(FunctionName=FUNCAO, Description=f"lado {lado}")["Version"]


def apontar_producao(funcoes, versao: str) -> None:
    """Rollout e rollback são a mesma operação: mover o alias."""
    try:
        funcoes.update_alias(FunctionName=FUNCAO, Name="producao", FunctionVersion=versao)
    except funcoes.exceptions.ResourceNotFoundException:
        funcoes.create_alias(FunctionName=FUNCAO, Name="producao", FunctionVersion=versao)


def configuracao_em_producao(funcoes) -> tuple[str, int]:
    versao = funcoes.get_alias(FunctionName=FUNCAO, Name="producao")["FunctionVersion"]
    config = funcoes.get_function_configuration(FunctionName=FUNCAO, Qualifier=versao)
    return versao, int(config["Environment"]["Variables"]["LADO_MAXIMO"])
