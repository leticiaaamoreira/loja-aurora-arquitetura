"""Adaptador de frete. Sem a transportadora, a compra segue com a tabela de contingência."""
from .resiliencia import Disjuntor, DisjuntorAberto

TABELA_CONTINGENCIA_CENTAVOS = 2490


class TransportadoraSimulada:
    def __init__(self):
        self.fora = False

    def cotar(self, itens) -> int:
        if self.fora:
            raise ConnectionError("transportadora fora do ar")
        return 1790


class CotacaoDeFrete:
    def __init__(self, transportadora):
        self.transportadora = transportadora
        self.disjuntor = Disjuntor("transportadora", limite_falhas=2, espera_s=30)

    def cotar(self, itens) -> tuple[int, str]:
        try:
            return self.disjuntor.chamar(lambda: self.transportadora.cotar(itens)), "transportadora"
        except (ConnectionError, TimeoutError, DisjuntorAberto):
            return TABELA_CONTINGENCIA_CENTAVOS, "contingencia"
