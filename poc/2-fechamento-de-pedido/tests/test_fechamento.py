import os
import sys
from pathlib import Path

import pytest
import yaml
from moto import mock_aws

os.environ.setdefault("AWS_ACCESS_KEY_ID", "teste")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "teste")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fechamento.consumidores import ARQUIVO, VALIDADOR  # noqa: E402
from fechamento.mensageria import publicar_outbox  # noqa: E402
from fechamento.montagem import montar, novo_pedido  # noqa: E402


@pytest.fixture
def s():
    with mock_aws():
        yield montar()


def test_recusa_libera_estoque(s):
    s.provedor.modo = "recusar"
    assert s.saga.fechar(novo_pedido(s, "chave-0001")) == "RECUSADA"
    assert s.estoque.disponivel("PANELA-24") == 10
    assert publicar_outbox(s.banco, s.mensageria) == 0


def test_sem_estoque_nao_chama_pagamento(s):
    assert s.saga.fechar(novo_pedido(s, "chave-0002", [("PANELA-24", 11)])) == "RECUSADA"
    assert s.provedor.chamadas == 0


def test_reserva_e_tudo_ou_nada(s):
    s.saga.fechar(novo_pedido(s, "chave-0003", [("PANELA-24", 1), ("LIQ-900", 11)]))
    assert s.estoque.disponivel("PANELA-24") == 10


def test_exemplo_do_contrato_e_valido():
    doc = yaml.safe_load(ARQUIVO.read_text(encoding="utf-8"))
    VALIDADOR.validate(doc["components"]["messages"]["PedidoConfirmadoV1"]["examples"][0]["payload"])


def test_consumidor_aceita_campo_novo(s):
    doc = yaml.safe_load(ARQUIVO.read_text(encoding="utf-8"))
    exemplo = doc["components"]["messages"]["PedidoConfirmadoV1"]["examples"][0]["payload"]
    VALIDADOR.validate({**exemplo, "campoNovo": 1})
