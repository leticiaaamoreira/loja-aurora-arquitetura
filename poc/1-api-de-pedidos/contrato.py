"""Valida respostas reais contra docs/openapi.yaml."""
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate

ARQUIVO = Path(__file__).resolve().parents[2] / "docs" / "openapi.yaml"
SPEC = yaml.safe_load(ARQUIVO.read_text(encoding="utf-8"))


def validar_documento() -> None:
    validate(SPEC)


def _resolver(no):
    while isinstance(no, dict) and "$ref" in no:
        alvo = SPEC
        for parte in no["$ref"].lstrip("#/").split("/"):
            alvo = alvo[parte]
        no = alvo
    return no


def validar_resposta(metodo: str, rota: str, status: int, tipo: str, corpo) -> None:
    """rota é o caminho como escrito no contrato, por exemplo /pedidos/{pedidoId}."""
    respostas = SPEC["paths"][rota][metodo.lower()]["responses"]
    if str(status) not in respostas:
        raise AssertionError(f"{metodo} {rota}: status {status} não está no contrato")
    conteudo = _resolver(respostas[str(status)]).get("content", {})
    if tipo.split(";")[0] not in conteudo:
        raise AssertionError(f"{metodo} {rota} {status}: Content-Type {tipo} não está no contrato")
    esquema = dict(conteudo[tipo.split(";")[0]]["schema"])
    esquema["components"] = SPEC["components"]
    Draft202012Validator(esquema, format_checker=FormatChecker()).validate(corpo)
