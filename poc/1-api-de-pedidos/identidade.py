"""Emissor de tokens só para a POC. O par de chaves é gerado a cada execução e nunca vai ao Git."""
import time

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from pedidos.api.seguranca import AUDIENCIA, EMISSOR


def gerar_chaves() -> tuple[bytes, bytes]:
    chave = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    privada = chave.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                  serialization.NoEncryption())
    publica = chave.public_key().public_bytes(serialization.Encoding.PEM,
                                              serialization.PublicFormat.SubjectPublicKeyInfo)
    return privada, publica


def emitir(privada: bytes, sub: str, escopo: str, validade: int = 300) -> str:
    agora = int(time.time())
    return jwt.encode({"sub": sub, "scope": escopo, "iss": EMISSOR, "aud": AUDIENCIA,
                       "iat": agora, "exp": agora + validade}, privada, algorithm="RS256")
