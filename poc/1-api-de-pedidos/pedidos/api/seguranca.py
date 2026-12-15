"""Verificação do JWT, usada pelo gateway e repetida pela API (defesa em profundidade)."""
import os

import jwt

EMISSOR = "https://identidade.loja-aurora.example"
AUDIENCIA = "api-pedidos"


def chave_publica() -> str:
    with open(os.environ["JWT_PUBLIC_KEY_FILE"], encoding="utf-8") as arquivo:
        return arquivo.read()


def validar(autorizacao: str | None) -> dict:
    if not autorizacao or not autorizacao.startswith("Bearer "):
        raise jwt.InvalidTokenError("token ausente")
    return jwt.decode(autorizacao[7:], chave_publica(), algorithms=["RS256"],
                      audience=AUDIENCIA, issuer=EMISSOR,
                      options={"require": ["exp", "sub", "iss", "aud"]})


def escopo_exigido(metodo: str) -> str:
    return "pedidos:ler" if metodo == "GET" else "pedidos:escrever"
