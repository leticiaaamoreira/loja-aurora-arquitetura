import copy
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import contrato
from compatibilidade import quebras
from identidade import emitir, gerar_chaves
from pedidos.api.app import criar_app
from pedidos.dominio.pedido import Pedido, Produto, RegraDePedido

CATALOGO = {"A": Produto("A", "a", 100)}
CORPO = {"itens": [{"sku": "PANELA-24", "quantidade": 1}]}


@pytest.fixture
def api(tmp_path, monkeypatch):
    privada, publica = gerar_chaves()
    (tmp_path / "jwt.pub").write_bytes(publica)
    monkeypatch.setenv("JWT_PUBLIC_KEY_FILE", str(tmp_path / "jwt.pub"))
    token = emitir(privada, "ana", "pedidos:ler pedidos:escrever")
    return TestClient(criar_app()), {"Authorization": f"Bearer {token}"}


def test_dominio_calcula_total_com_preco_do_catalogo():
    assert Pedido.criar("c", [("A", 3)], CATALOGO).total_centavos == 300


@pytest.mark.parametrize("itens", [[], [("X", 1)], [("A", 0)], [("A", 21)], [("A", 1), ("A", 1)]])
def test_dominio_rejeita(itens):
    with pytest.raises(RegraDePedido):
        Pedido.criar("c", itens, CATALOGO)


def test_cancelamento_so_uma_vez(api):
    http, cab = api
    criado = http.post("/v1/pedidos", json=CORPO, headers={**cab, "Idempotency-Key": "abcdefgh"}).json()
    rota = f"/v1/pedidos/{criado['id']}/cancelamento"
    assert http.post(rota, headers=cab).json()["status"] == "cancelado"
    r = http.post(rota, headers=cab)
    assert r.status_code == 409
    contrato.validar_resposta("POST", "/pedidos/{pedidoId}/cancelamento", 409, r.headers["content-type"], r.json())


def test_erros_seguem_o_contrato(api):
    http, cab = api
    for corpo, extra, status in [({"itens": []}, {"Idempotency-Key": "abcdefgh"}, 422),
                                 (CORPO, {}, 400)]:
        r = http.post("/v1/pedidos", json=corpo, headers={**cab, **extra})
        assert r.status_code == status
        contrato.validar_resposta("POST", "/pedidos", status, r.headers["content-type"], r.json())
    r = http.get("/v1/pedidos/nao-existe", headers=cab)
    contrato.validar_resposta("GET", "/pedidos/{pedidoId}", 404, r.headers["content-type"], r.json())


def test_rotas_implementadas_sao_as_do_contrato(api):
    http, _ = api
    implementadas = {(m.lower(), rota.removeprefix("/v1").replace("pedido_id", "pedidoId"))
                     for rota, ops in http.app.openapi()["paths"].items() for m in ops}
    contratadas = {(m, rota) for rota, ops in contrato.SPEC["paths"].items() for m in ops}
    assert implementadas == contratadas


def test_campo_opcional_novo_e_compativel():
    novo = copy.deepcopy(contrato.SPEC)
    novo["components"]["schemas"]["Pedido"]["properties"]["previsaoEntrega"] = {"type": "string"}
    assert quebras(contrato.SPEC, novo) == []


def test_dominio_nao_depende_de_framework():
    """Verificação de modificabilidade: a regra de pedido não importa HTTP nem banco."""
    pasta = Path(__file__).resolve().parents[1] / "pedidos" / "dominio"
    proibidos = ("fastapi", "sqlite3", "httpx", "starlette", "..api", "..infraestrutura")
    for arquivo in pasta.glob("*.py"):
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            if linha.startswith(("import ", "from ")):
                assert not any(p in linha for p in proibidos), f"{arquivo.name}: {linha}"
