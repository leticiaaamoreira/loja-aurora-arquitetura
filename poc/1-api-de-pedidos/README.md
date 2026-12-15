# POC 1 · API de Pedidos

API em camadas que cumpre [`docs/openapi.yaml`](../../docs/openapi.yaml), atrás de um gateway em processo separado.

## Executar

Pré-requisito: Python 3.12 ou mais novo. Não precisa de Docker nem de conta na nuvem.

```bash
cd poc/1-api-de-pedidos
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
python -m pytest -q
python demo.py                   # usa as portas 8000 (gateway) e 8001 (API)
```

## Organização

| Pasta ou arquivo | Camada ou papel |
|---|---|
| `pedidos/dominio/` | Regra de pedido, sem framework |
| `pedidos/aplicacao/` | Casos de uso e idempotência |
| `pedidos/infraestrutura/` | SQLite |
| `pedidos/api/` | HTTP, JWT, problem+json |
| `gateway/` | JWT, escopo, limite de tráfego, correlação |
| `contrato.py`, `compatibilidade.py` | Verificações de contrato |
| `identidade.py` | Emissor de tokens da demonstração |

## Limites

- O limite de tráfego fica em memória, em uma instância.
- O banco é SQLite em memória; some ao encerrar.
- Gateway e API falam HTTP local, sem TLS.
- Esta API não dispara a SAGA por rede; a POC 2 reutiliza o domínio e o caso de uso daqui.

## Origem

Código escrito para este trabalho; nenhum trecho das ODAs foi copiado.

[Evidência](evidencia.md)
