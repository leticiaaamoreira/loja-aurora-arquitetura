# Evidência

Saída copiada do terminal em 15/12/2026 19:56 -03, em ambiente virtual novo, com Python 3.13.18 no Linux.

```text
$ python -m pytest -q
...........                                                              [100%]
=============================== warnings summary ===============================
.venv/lib/python3.13/site-packages/fastapi/testclient.py:1
  /tmp/claude-0/-home-claude/9d7b9dd8-1650-5b1d-8e05-0c9339b4ea08/scratchpad/limpo/poc/1-api-de-pedidos/.venv/lib/python3.13/site-packages/fastapi/testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
11 passed, 1 warning in 1.33s
[código de saída: 0]
```

```text
$ python demo.py
### docs/openapi.yaml é um documento OpenAPI 3.1 válido

### 401 sem token
POST /v1/pedidos -> 401
x-correlation-id: 194bd3d7-2529-4764-b7e7-e91c4e9e2a33
{"type":"https://loja-aurora.example/erros/nao_autenticado","title":"Token ausente ou inválido","status":401,"codigo":"nao_autenticado","correlacaoId":"194bd3d7-2529-4764-b7e7-e91c4e9e2a33"}
contrato: OK

### 403 sem o escopo pedidos:escrever
POST /v1/pedidos -> 403
x-correlation-id: b285acb6-5352-4733-9f4f-5a107cdd1c4b
{"type":"https://loja-aurora.example/erros/escopo_insuficiente","title":"Escopo insuficiente","status":403,"codigo":"escopo_insuficiente","correlacaoId":"b285acb6-5352-4733-9f4f-5a107cdd1c4b"}
contrato: OK

### 201 pedido criado
POST /v1/pedidos -> 201
location: /v1/pedidos/b0139135-5def-47d2-a1c9-96330f7d3c08
x-correlation-id: demo-correlacao-0001
{"id":"b0139135-5def-47d2-a1c9-96330f7d3c08","status":"recebido","criadoEm":"2026-12-15T22:56:28+00:00","totalCentavos":18970,"itens":[{"sku":"PANELA-24","quantidade":1,"precoUnitarioCentavos":8990},{"sku":"POTE-KIT5","quantidade":2,"precoUnitarioCentavos":4990}]}
contrato: OK

### Clique duplo: mesma Idempotency-Key
POST /v1/pedidos -> 201
location: /v1/pedidos/b0139135-5def-47d2-a1c9-96330f7d3c08
idempotent-replayed: true
x-correlation-id: demo-correlacao-0001
{"id":"b0139135-5def-47d2-a1c9-96330f7d3c08","status":"recebido","criadoEm":"2026-12-15T22:56:28+00:00","totalCentavos":18970,"itens":[{"sku":"PANELA-24","quantidade":1,"precoUnitarioCentavos":8990},{"sku":"POTE-KIT5","quantidade":2,"precoUnitarioCentavos":4990}]}
contrato: OK
mesmo pedido nas duas chamadas: True

### 422 mesma chave com outro corpo
POST /v1/pedidos -> 422
x-correlation-id: demo-correlacao-0001
{"type":"https://loja-aurora.example/erros/chave_reutilizada","title":"Idempotency-Key usada com outro corpo","status":422,"codigo":"chave_reutilizada","correlacaoId":"demo-correlacao-0001"}
contrato: OK

### 200 consulta do pedido
GET /v1/pedidos/b0139135-5def-47d2-a1c9-96330f7d3c08 -> 200
x-correlation-id: 0461c258-ef54-47bb-ae5a-58a372c08dd4
{"id":"b0139135-5def-47d2-a1c9-96330f7d3c08","status":"recebido","criadoEm":"2026-12-15T22:56:28+00:00","totalCentavos":18970,"itens":[{"sku":"PANELA-24","quantidade":1,"precoUnitarioCentavos":8990},{"sku":"POTE-KIT5","quantidade":2,"precoUnitarioCentavos":4990}]}
contrato: OK

### 403 outro cliente consulta o pedido
GET /v1/pedidos/b0139135-5def-47d2-a1c9-96330f7d3c08 -> 403
x-correlation-id: 3e300c44-9976-42e9-a636-7f7738b9ea95
{"type":"https://loja-aurora.example/erros/pedido_de_outro_cliente","title":"Acesso negado","status":403,"codigo":"pedido_de_outro_cliente","correlacaoId":"3e300c44-9976-42e9-a636-7f7738b9ea95"}
contrato: OK

### 200 lista (um único pedido apesar do clique duplo)
GET /v1/pedidos -> 200
x-correlation-id: 1c0893ef-618b-4e6a-ac37-905b8d8eaf08
{"dados":[{"id":"b0139135-5def-47d2-a1c9-96330f7d3c08","status":"recebido","criadoEm":"2026-12-15T22:56:28+00:00","totalCentavos":18970,"itens":[{"sku":"PANELA-24","quantidade":1,"precoUnitarioCentavos":8990},{"sku":"POTE-KIT5","quantidade":2,"precoUnitarioCentavos":4990}]}]}
contrato: OK

### 429 rajada de 12 consultas do cliente-robo (limite: 8 de rajada, 1 por segundo)
status: [200, 200, 200, 200, 200, 200, 200, 200, 429, 429, 429, 429]

### primeira resposta bloqueada
GET /v1/pedidos -> 429
retry-after: 1
x-correlation-id: ebce21c3-846b-4ace-9bca-17506dbfed6b
{"type":"https://loja-aurora.example/erros/limite_excedido","title":"Limite de requisições excedido","status":429,"codigo":"limite_excedido","correlacaoId":"ebce21c3-846b-4ace-9bca-17506dbfed6b"}
contrato: OK

### Evolução de contrato: renomear totalCentavos para valorTotal
quebra detectada: campo removido ou renomeado: Pedido.totalCentavos

### Correlação: linhas de log do identificador demo-correlacao-0001
{"hora": "22:56:28.192", "servico": "api-pedidos", "correlacao": "demo-correlacao-0001", "evento": "pedido_criado", "pedidoId": "b0139135-5def-47d2-a1c9-96330f7d3c08"}
{"hora": "22:56:28.193", "servico": "api-pedidos", "correlacao": "demo-correlacao-0001", "evento": "requisicao", "metodo": "POST", "rota": "/v1/pedidos", "status": 201, "cliente": "cliente-ana"}
{"hora": "22:56:28.194", "servico": "gateway", "correlacao": "demo-correlacao-0001", "evento": "repassado", "rota": "/v1/pedidos", "status": 201}
{"hora": "22:56:28.198", "servico": "api-pedidos", "correlacao": "demo-correlacao-0001", "evento": "pedido_reaproveitado", "pedidoId": "b0139135-5def-47d2-a1c9-96330f7d3c08"}
{"hora": "22:56:28.198", "servico": "api-pedidos", "correlacao": "demo-correlacao-0001", "evento": "requisicao", "metodo": "POST", "rota": "/v1/pedidos", "status": 201, "cliente": "cliente-ana"}
{"hora": "22:56:28.199", "servico": "gateway", "correlacao": "demo-correlacao-0001", "evento": "repassado", "rota": "/v1/pedidos", "status": 201}
{"hora": "22:56:28.202", "servico": "api-pedidos", "correlacao": "demo-correlacao-0001", "evento": "requisicao", "metodo": "POST", "rota": "/v1/pedidos", "status": 422, "cliente": "cliente-ana"}
{"hora": "22:56:28.203", "servico": "gateway", "correlacao": "demo-correlacao-0001", "evento": "repassado", "rota": "/v1/pedidos", "status": 422}
[código de saída: 0]
```
