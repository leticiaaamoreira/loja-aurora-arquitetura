"""Camada HTTP: traduz requisições para casos de uso e erros para problem+json."""
import uuid

import jwt
from fastapi import FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from ..aplicacao.servicos import AcessoNegado, ChaveReutilizada, NaoEncontrado, ServicoDePedidos
from ..dominio.pedido import RegraDePedido
from ..infraestrutura.repositorio_sqlite import RepositorioSqlite
from .registro import problema, registrar
from .seguranca import escopo_exigido, validar


class ItemEntrada(BaseModel):
    model_config = ConfigDict(strict=True)
    sku: str
    quantidade: int


class PedidoEntrada(BaseModel):
    itens: list[ItemEntrada] = Field(...)


def representar(p) -> dict:
    return {"id": p.id, "status": p.status, "criadoEm": p.criado_em, "totalCentavos": p.total_centavos,
            "itens": [{"sku": i.sku, "quantidade": i.quantidade,
                       "precoUnitarioCentavos": i.preco_unitario_centavos} for i in p.itens]}


def criar_app(repo=None) -> FastAPI:
    app = FastAPI(title="API de Pedidos", version="1.0.0")
    servico = ServicoDePedidos(repo or RepositorioSqlite())

    @app.middleware("http")
    async def contexto(request: Request, call_next):
        correlacao = request.headers.get("x-correlation-id") or str(uuid.uuid4())
        request.state.correlacao = correlacao
        try:
            claims = validar(request.headers.get("authorization"))
        except jwt.InvalidTokenError:
            return problema(401, "nao_autenticado", "Token ausente ou inválido", correlacao,
                            cabecalhos={"WWW-Authenticate": "Bearer"})
        if escopo_exigido(request.method) not in claims.get("scope", "").split():
            return problema(403, "escopo_insuficiente", "Escopo insuficiente", correlacao)
        request.state.cliente = claims["sub"]
        resposta = await call_next(request)
        resposta.headers["X-Correlation-Id"] = correlacao
        registrar("api-pedidos", correlacao, "requisicao", metodo=request.method,
                  rota=request.url.path, status=resposta.status_code, cliente=claims["sub"])
        return resposta

    def erro(status, codigo, titulo):
        async def tratar(request: Request, exc):
            return problema(status, codigo, titulo, request.state.correlacao)
        return tratar

    app.add_exception_handler(NaoEncontrado, erro(404, "pedido_nao_encontrado", "Pedido não encontrado"))
    app.add_exception_handler(AcessoNegado, erro(403, "pedido_de_outro_cliente", "Acesso negado"))
    app.add_exception_handler(ChaveReutilizada,
                              erro(422, "chave_reutilizada", "Idempotency-Key usada com outro corpo"))
    app.add_exception_handler(RequestValidationError, erro(400, "requisicao_invalida", "Requisição inválida"))

    @app.exception_handler(RegraDePedido)
    async def regra(request: Request, exc: RegraDePedido):
        status = 409 if exc.codigo == "pedido_nao_cancelavel" else 422
        return problema(status, exc.codigo, "Regra de pedido violada", request.state.correlacao, exc.detalhe)

    @app.post("/v1/pedidos", status_code=201)
    def criar(corpo: PedidoEntrada, request: Request,
              idempotency_key: str = Header(..., min_length=8, max_length=128)):
        pedido, repetido = servico.criar(request.state.cliente, idempotency_key,
                                         [(i.sku, i.quantidade) for i in corpo.itens])
        registrar("api-pedidos", request.state.correlacao,
                  "pedido_reaproveitado" if repetido else "pedido_criado", pedidoId=pedido.id)
        cabecalhos = {"Location": f"/v1/pedidos/{pedido.id}"}
        if repetido:
            cabecalhos["Idempotent-Replayed"] = "true"
        return JSONResponse(representar(pedido), status_code=201, headers=cabecalhos)

    @app.get("/v1/pedidos")
    def listar(request: Request, limite: int = 20):
        limite = max(1, min(limite, 100))
        return {"dados": [representar(p) for p in servico.listar(request.state.cliente, limite)]}

    @app.get("/v1/pedidos/{pedido_id}")
    def obter(pedido_id: str, request: Request):
        return representar(servico.obter(request.state.cliente, pedido_id))

    @app.post("/v1/pedidos/{pedido_id}/cancelamento")
    def cancelar(pedido_id: str, request: Request):
        return representar(servico.cancelar(request.state.cliente, pedido_id))

    return app
