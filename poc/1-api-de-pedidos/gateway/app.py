"""Gateway: autenticação, escopo, limite de tráfego e correlação antes da API."""
import os
import threading
import time
import uuid

import httpx
import jwt
from fastapi import FastAPI, Request, Response

from pedidos.api.registro import problema, registrar
from pedidos.api.seguranca import escopo_exigido, validar


class BaldeDeFichas:
    """Limite por cliente (sub do token). Em memória: vale para uma instância."""

    def __init__(self, capacidade: int, por_segundo: float):
        self.capacidade, self.por_segundo = capacidade, por_segundo
        self.baldes: dict[str, tuple[float, float]] = {}
        self.trava = threading.Lock()

    def consumir(self, cliente: str) -> float:
        """Retorna 0 se liberou, ou os segundos até haver uma ficha."""
        with self.trava:
            agora = time.monotonic()
            fichas, antes = self.baldes.get(cliente, (self.capacidade, agora))
            fichas = min(self.capacidade, fichas + (agora - antes) * self.por_segundo)
            if fichas >= 1:
                self.baldes[cliente] = (fichas - 1, agora)
                return 0
            self.baldes[cliente] = (fichas, agora)
            return (1 - fichas) / self.por_segundo


def criar_gateway(destino: str | None = None, transporte=None) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    limite = BaldeDeFichas(int(os.getenv("LIMITE_RAJADA", "8")), float(os.getenv("LIMITE_POR_SEGUNDO", "1")))
    cliente_http = httpx.AsyncClient(base_url=destino or os.getenv("API_URL", "http://127.0.0.1:8001"),
                                     transport=transporte, timeout=2.0)

    @app.api_route("/{caminho:path}", methods=["GET", "POST"])
    async def repassar(caminho: str, request: Request):
        correlacao = request.headers.get("x-correlation-id") or str(uuid.uuid4())

        def negar(status, codigo, titulo, cabecalhos=None):
            registrar("gateway", correlacao, "negado", rota="/" + caminho, status=status, motivo=codigo)
            return problema(status, codigo, titulo, correlacao, cabecalhos=cabecalhos)

        try:
            claims = validar(request.headers.get("authorization"))
        except jwt.InvalidTokenError:
            return negar(401, "nao_autenticado", "Token ausente ou inválido", {"WWW-Authenticate": "Bearer"})
        if escopo_exigido(request.method) not in claims.get("scope", "").split():
            return negar(403, "escopo_insuficiente", "Escopo insuficiente")
        espera = limite.consumir(claims["sub"])
        if espera:
            return negar(429, "limite_excedido", "Limite de requisições excedido",
                         {"Retry-After": str(max(1, round(espera)))})

        repassados = {k: v for k, v in request.headers.items()
                      if k in ("authorization", "content-type", "idempotency-key")}
        repassados["x-correlation-id"] = correlacao
        try:
            r = await cliente_http.request(request.method, "/" + caminho, params=request.query_params,
                                           content=await request.body(), headers=repassados)
        except httpx.HTTPError:
            return negar(503, "api_indisponivel", "API de Pedidos indisponível", {"Retry-After": "5"})
        registrar("gateway", correlacao, "repassado", rota="/" + caminho, status=r.status_code)
        saida = {k: v for k, v in r.headers.items()
                 if k in ("content-type", "location", "idempotent-replayed", "x-correlation-id", "www-authenticate")}
        return Response(r.content, r.status_code, headers=saida)

    return app
