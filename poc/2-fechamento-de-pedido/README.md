# POC 2 · Fechamento de pedido

SAGA orquestrada com estoque, pagamento e frete simulados; outbox; SNS FIFO e SQS FIFO no Moto; consumidores idempotentes de [`PedidoConfirmado.v1`](../../docs/pedido-confirmado.yaml).

## Executar

Pré-requisito: Python 3.12 ou mais novo. Não precisa de Docker nem de conta na nuvem.

```bash
cd poc/2-fechamento-de-pedido
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
python -m pytest -q
python demo.py
```

## Cenários

| Exigência do trabalho | Cenário do `demo.py` |
|---|---|
| Pagamento recusado com estoque liberado | 3 |
| Disjuntor aberto | 4 |
| Compensação em `requer_intervencao` | 5 |
| Mensagem repetida com uma só nota fiscal | 6 |
| Mensagem inválida na DLQ | 7 |

Os demais (1, 2, 8 a 11) cobrem caminho feliz, clique duplo, outbox, retomada, concorrência de estoque e transportadora fora do ar.

## Limites

- Estoque, pagamento e transportadora são simulados; SQLite no lugar do PostgreSQL.
- O Moto reproduz a API do SNS e do SQS, não a latência nem as cotas da AWS.
- A visibilidade das mensagens é zerada para a demonstração ser rápida.
- A SAGA não atualiza o status no repositório da POC 1.

## Origem

Usa a regra de pedido da [POC 1](../1-api-de-pedidos/). Nenhum trecho das ODAs foi copiado.

[Evidência](evidencia.md)
