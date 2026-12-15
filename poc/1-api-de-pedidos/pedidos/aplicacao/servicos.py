"""Casos de uso. Dependem do domínio e de portas; não conhecem HTTP nem SQL."""
import hashlib
import json
from typing import Protocol

from ..dominio.pedido import Pedido, Produto


class Repositorio(Protocol):
    def catalogo(self) -> dict[str, Produto]: ...
    def salvar_com_chave(self, pedido: Pedido, chave: str, impressao: str) -> tuple[Pedido, str]: ...
    def por_chave(self, cliente_id: str, chave: str) -> tuple[Pedido, str] | None: ...
    def obter(self, pedido_id: str) -> Pedido | None: ...
    def listar(self, cliente_id: str, limite: int) -> list[Pedido]: ...
    def atualizar(self, pedido: Pedido) -> None: ...


class ChaveReutilizada(Exception):
    pass


class NaoEncontrado(Exception):
    pass


class AcessoNegado(Exception):
    pass


class ServicoDePedidos:
    def __init__(self, repo: Repositorio):
        self.repo = repo

    def criar(self, cliente_id: str, chave: str, itens: list[tuple[str, int]]) -> tuple[Pedido, bool]:
        """Retorna (pedido, repetido). Mesma chave e mesmo corpo devolvem o mesmo pedido."""
        impressao = hashlib.sha256(json.dumps(sorted(itens)).encode()).hexdigest()
        existente = self.repo.por_chave(cliente_id, chave)
        if existente is None:
            pedido = Pedido.criar(cliente_id, itens, self.repo.catalogo())
            gravado, impressao_gravada = self.repo.salvar_com_chave(pedido, chave, impressao)
            repetido = gravado.id != pedido.id  # perdeu a corrida para outra requisição
        else:
            gravado, impressao_gravada = existente
            repetido = True
        if impressao_gravada != impressao:
            raise ChaveReutilizada()
        return gravado, repetido

    def obter(self, cliente_id: str, pedido_id: str) -> Pedido:
        pedido = self.repo.obter(pedido_id)
        if pedido is None:
            raise NaoEncontrado()
        if pedido.cliente_id != cliente_id:
            raise AcessoNegado()
        return pedido

    def listar(self, cliente_id: str, limite: int) -> list[Pedido]:
        return self.repo.listar(cliente_id, limite)

    def cancelar(self, cliente_id: str, pedido_id: str) -> Pedido:
        pedido = self.obter(cliente_id, pedido_id)
        pedido.cancelar()
        self.repo.atualizar(pedido)
        return pedido
