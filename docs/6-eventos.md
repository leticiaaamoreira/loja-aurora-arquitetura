# 6 · Eventos

## Restrição

Nota fiscal, notificação e entrega não podem atrasar nem derrubar o fechamento, e nenhuma mensagem repetida pode gerar um segundo efeito.

## Eventos do pedido

| Evento (fato passado) | Produtor | Consumidores |
|---|---|---|
| `PedidoRecebido` | Vendas | Notificações |
| `PedidoConfirmado` | Vendas | Nota fiscal, Notificações, Entrega |
| `PedidoRecusado` | Vendas | Notificações |
| `PedidoCancelado` | Vendas | Fiscal, Entrega, Notificações |
| `EstoqueAlterado` | Vendas | Vitrine |
| `NotaFiscalEmitida` | Pós-venda | Entrega, Notificações |
| `PedidoExpedido`, `EntregaConcluida` | Pós-venda | Vendas, Notificações |

Comando pede que algo aconteça e tem um destinatário (autorizar pagamento); evento informa o que aconteceu e não sabe quem lê. A SAGA envia comandos por chamada direta e publica eventos.

## Contrato de `PedidoConfirmado.v1`

[`pedido-confirmado.yaml`](pedido-confirmado.yaml) (AsyncAPI 3.0). Leva `idEvento`, `correlacaoId`, `pedidoId`, `clienteId`, total e itens. Não leva nome, CPF nem endereço: o emissor de nota consulta o cadastro, com autorização, no momento de emitir.

## Broker: fila, tópico ou log

| | Fila | Tópico com filas | Log |
|---|---|---|---|
| Vários consumidores independentes | Não | Sim | Sim |
| Reprocessar histórico | Não | Limitado (arquivo do SNS FIFO) | Sim |
| DLQ por consumidor | Sim | Sim | Precisa construir |
| Operação | Gerenciada | Gerenciada | Cluster a dimensionar |

**Escolha:** tópico **SNS FIFO** com uma fila **SQS FIFO** por consumidor. É broker, sem mediator: a coordenação que exige ordem está na SAGA.

```mermaid
flowchart LR
  o[(outbox)] --> r[Relay] --> t{{pedidos.fifo}}
  t --> q1[[nota-fiscal.fifo]] --> c1[Nota fiscal + inbox]
  t --> q2[[notificacoes.fifo]] --> c2[Notificações + inbox]
  t --> q3[[entrega.fifo]] --> c3[Entrega + inbox]
  q1 -. 3 falhas .-> d1[[nota-fiscal-dlq.fifo]]
  q2 -. 3 falhas .-> d2[[notificacoes-dlq.fifo]]
```

## Partição, grupos e ordem

| Conceito | Aqui |
|---|---|
| Chave de partição e de ordem | `MessageGroupId = pedidoId` |
| Grupo de consumidores | Uma fila por consumidor lógico; réplicas competem pela mesma fila |
| Atraso | Idade da mensagem mais antiga e profundidade da fila |
| Ordem | Garantida dentro do pedido, não entre pedidos |

Cada grupo entrega até 300 mensagens por segundo ([documentação do SNS](https://docs.aws.amazon.com/sns/latest/dg/fifo-message-grouping.html)); como o grupo é o pedido, o pico de 2 pedidos/s fica muito abaixo.

## Outbox, inbox e idempotência

- **Outbox:** o estado `CONFIRMADA` e o evento são gravados na mesma transação. O relay publica depois; broker fora do ar não perde evento.
- **Inbox:** o consumidor grava `idEvento` e o efeito na mesma transação. A entrega é pelo menos uma vez, e a deduplicação do FIFO cobre apenas uma janela de 5 minutos.
- **Efeito externo:** ao chamar o emissor de nota, usar `pedidoId` como chave; se o emissor não aceitar chave, consultar antes de emitir. A inbox sozinha não protege uma chamada externa que respondeu depois do prazo.

## DLQ

Após 3 recebimentos sem confirmação, a mensagem vai para a DLQ do consumidor, com retenção de 14 dias e alarme. O time dono corrige a causa e reenvia. Em fila FIFO, mover uma mensagem para a DLQ libera as seguintes do mesmo pedido: o consumidor precisa tolerar um evento fora de sequência, por exemplo recusando `PedidoCancelado` de um pedido que não conhece até que o anterior seja reprocessado.

## Evolução do esquema

Dentro de `v1`, só campos opcionais; consumidores ignoram o que não conhecem. Mudança incompatível publica `v2` em paralelo até o último consumidor migrar.

## Tecnologia

| Opção | Avaliação |
|---|---|
| **SNS + SQS FIFO** | Gerenciado, sem servidor, DLQ nativa, atende o volume |
| RabbitMQ (Amazon MQ) | Roteamento rico; há broker a dimensionar e atualizar |
| Kafka (Amazon MSK) | Retenção e releitura; custo e operação sem consumidor que precise disso hoje |

**Evidência:** [POC 2](../poc/2-fechamento-de-pedido/evidencia.md), cenários 1, 6, 7 e 8, sobre o Moto. O Moto reproduz a API, não os limites de vazão nem a latência da AWS.

Decisão: [ADR-005](../adr/ADR-005-mensageria.md).
