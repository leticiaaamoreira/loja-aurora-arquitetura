"""Sobe gateway e API em processos separados e exercita o contrato por HTTP."""
import copy
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

import contrato
from compatibilidade import quebras
from identidade import emitir, gerar_chaves

AQUI = Path(__file__).parent
GATEWAY = "http://127.0.0.1:8000"


def subir(fabrica: str, porta: int, log, ambiente):
    return subprocess.Popen([sys.executable, "-m", "uvicorn", fabrica, "--factory", "--port", str(porta),
                             "--log-level", "warning"], cwd=AQUI, env=ambiente, stdout=log,
                            stderr=subprocess.STDOUT)


def esperar(url):
    for _ in range(100):
        try:
            httpx.get(url, timeout=0.5)
            return
        except httpx.HTTPError:
            time.sleep(0.1)
    raise SystemExit(f"servidor não respondeu: {url}")


def mostrar(titulo, r, rota=None):
    print(f"\n### {titulo}")
    print(f"{r.request.method} {r.request.url.path} -> {r.status_code}")
    for nome in ("location", "idempotent-replayed", "retry-after", "x-correlation-id"):
        if nome in r.headers:
            print(f"{nome}: {r.headers[nome]}")
    print(r.text)
    if rota:
        contrato.validar_resposta(r.request.method, rota, r.status_code, r.headers["content-type"], r.json())
        print("contrato: OK")


def main():
    privada, publica = gerar_chaves()
    with tempfile.TemporaryDirectory() as pasta:
        arquivo_chave = Path(pasta) / "jwt.pub"
        arquivo_chave.write_bytes(publica)
        ambiente = {**os.environ, "JWT_PUBLIC_KEY_FILE": str(arquivo_chave), "PYTHONUTF8": "1"}
        log = open(Path(pasta) / "servidores.log", "w+", encoding="utf-8")
        processos = [subir("pedidos.api.app:criar_app", 8001, log, ambiente),
                     subir("gateway.app:criar_gateway", 8000, log, ambiente)]
        try:
            esperar("http://127.0.0.1:8001/")
            esperar(GATEWAY + "/")
            cenarios(privada)
            time.sleep(0.3)
        finally:
            for p in processos:
                p.terminate()
                p.wait()
        log.flush()
        log.seek(0)
        linhas = log.read().splitlines()
        print("\n### Correlação: linhas de log do identificador demo-correlacao-0001")
        print("\n".join(linha for linha in linhas if "demo-correlacao-0001" in linha))


def cenarios(privada):
    contrato.validar_documento()
    print("### docs/openapi.yaml é um documento OpenAPI 3.1 válido")

    def cab(sub="cliente-ana", escopo="pedidos:ler pedidos:escrever", **extra):
        return {"Authorization": f"Bearer {emitir(privada, sub, escopo)}", **extra}

    corpo = {"itens": [{"sku": "PANELA-24", "quantidade": 1}, {"sku": "POTE-KIT5", "quantidade": 2}]}
    http = httpx.Client(base_url=GATEWAY + "/v1", timeout=5)

    mostrar("401 sem token", http.post("/pedidos", json=corpo), "/pedidos")
    mostrar("403 sem o escopo pedidos:escrever",
            http.post("/pedidos", json=corpo, headers=cab(escopo="pedidos:ler", **{"Idempotency-Key": "chave-0001"})),
            "/pedidos")

    criacao = cab(**{"Idempotency-Key": "clique-finalizar-001", "X-Correlation-Id": "demo-correlacao-0001"})
    primeiro = http.post("/pedidos", json=corpo, headers=criacao)
    mostrar("201 pedido criado", primeiro, "/pedidos")
    segundo = http.post("/pedidos", json=corpo, headers=criacao)
    mostrar("Clique duplo: mesma Idempotency-Key", segundo, "/pedidos")
    assert primeiro.json()["id"] == segundo.json()["id"]
    print(f"mesmo pedido nas duas chamadas: {primeiro.json()['id'] == segundo.json()['id']}")

    mostrar("422 mesma chave com outro corpo",
            http.post("/pedidos", json={"itens": [{"sku": "LIQ-900", "quantidade": 1}]}, headers=criacao), "/pedidos")

    pedido_id = primeiro.json()["id"]
    mostrar("200 consulta do pedido", http.get(f"/pedidos/{pedido_id}", headers=cab()), "/pedidos/{pedidoId}")
    mostrar("403 outro cliente consulta o pedido",
            http.get(f"/pedidos/{pedido_id}", headers=cab(sub="cliente-bruno")), "/pedidos/{pedidoId}")
    lista = http.get("/pedidos", headers=cab())
    mostrar("200 lista (um único pedido apesar do clique duplo)", lista, "/pedidos")
    assert len(lista.json()["dados"]) == 1

    print("\n### 429 rajada de 12 consultas do cliente-robo (limite: 8 de rajada, 1 por segundo)")
    robo = cab(sub="cliente-robo")
    respostas = [http.get("/pedidos", headers=robo) for _ in range(12)]
    print("status:", [r.status_code for r in respostas])
    mostrar("primeira resposta bloqueada", next(r for r in respostas if r.status_code == 429), "/pedidos")

    print("\n### Evolução de contrato: renomear totalCentavos para valorTotal")
    renomeado = copy.deepcopy(contrato.SPEC)
    esquema = renomeado["components"]["schemas"]["Pedido"]
    esquema["properties"]["valorTotal"] = esquema["properties"].pop("totalCentavos")
    for erro in quebras(contrato.SPEC, renomeado):
        print("quebra detectada:", erro)


if __name__ == "__main__":
    main()
