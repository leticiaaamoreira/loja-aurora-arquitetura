"""Nova tentativa com espera exponencial e disjuntor (fechado, aberto, meio-aberto)."""
import random
import time


class DisjuntorAberto(Exception):
    pass


class Disjuntor:
    def __init__(self, nome: str, limite_falhas: int = 3, espera_s: float = 1.0, relogio=time.monotonic):
        self.nome, self.limite, self.espera, self.relogio = nome, limite_falhas, espera_s, relogio
        self.falhas, self.aberto_em = 0, None

    @property
    def estado(self) -> str:
        if self.aberto_em is None:
            return "fechado"
        return "meio-aberto" if self.relogio() - self.aberto_em >= self.espera else "aberto"

    def chamar(self, funcao):
        if self.estado == "aberto":
            raise DisjuntorAberto(self.nome)
        try:
            resultado = funcao()
        except (TimeoutError, ConnectionError):
            self.falhas += 1
            if self.falhas >= self.limite or self.aberto_em is not None:
                self.aberto_em = self.relogio()
            raise
        except Exception:
            # Resposta de negócio (ex.: cartão recusado) prova que o provedor está no ar.
            self.falhas, self.aberto_em = 0, None
            raise
        self.falhas, self.aberto_em = 0, None
        return resultado


def com_tentativas(funcao, tentativas: int = 3, base_s: float = 0.05, ao_falhar=None):
    """Só repete falhas transitórias. A operação repetida precisa ser idempotente."""
    for numero in range(1, tentativas + 1):
        try:
            return funcao()
        except (TimeoutError, ConnectionError) as erro:
            if ao_falhar:
                ao_falhar(numero, erro)
            if numero == tentativas:
                raise
            time.sleep(base_s * 2 ** (numero - 1) * random.uniform(0.8, 1.2))
