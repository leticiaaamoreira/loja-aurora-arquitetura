# ADR-005 · SNS FIFO com uma fila SQS FIFO por consumidor

- **Estado:** aceita
- **Data:** 2026-12-15
- **Parte:** [6 · Eventos](../docs/6-eventos.md)

## Contexto

Três consumidores do pedido confirmado, pico de 2 pedidos/s, sem time de infraestrutura, e exigência de efeito único.

## Forças

Operação · isolamento entre consumidores · ordem por pedido · tratamento de falha · releitura de histórico.

## Alternativas

| Alternativa | Operação | Isolamento | Ordem | Falhas | Releitura |
|---|---|---|---|---|---|
| Chamada HTTP direta | Nenhuma extra | Nenhum | Do chamador | Manual | Não |
| RabbitMQ gerenciado | Média | Fila por consumidor | Por fila | DLQ | Não nas filas clássicas |
| Kafka gerenciado | Alta | Grupo de consumidores | Por partição | A construir | Sim |
| **SNS + SQS FIFO** | Baixa | Fila por consumidor | Por grupo | DLQ nativa | Limitada |

## Decisão

SNS FIFO `pedidos.fifo`, SQS FIFO por consumidor, `MessageGroupId = pedidoId`, outbox no produtor, inbox no consumidor, DLQ após 3 recebimentos.

## Caso real: LinkedIn (contra adotar um log agora)

O LinkedIn criou o Kafka porque ligar cada origem a cada destino crescia em ordem quadrática de integrações; o log central passou a receber dezenas de bilhões de mensagens por dia ([Jay Kreps, "The Log"](https://engineering.linkedin.com/distributed-systems/log-what-every-software-engineer-should-know-about-real-time-datas-unifying)).

**O que aproveitamos:** publicar uma vez e deixar cada consumidor independente. **Por que não o log:** a Loja tem poucos produtores e consumidores, volume ordens de grandeza menor e nenhuma necessidade atual de reler meses de eventos.

## Consequências

- (+) Sem broker para operar; consumidor novo é uma fila e uma assinatura.
- (−) Releitura limitada; um consumidor novo não recebe o passado sem carga à parte.
- (−) Dependência do provedor.

Evidência: [POC 2](../poc/2-fechamento-de-pedido/evidencia.md).

## Gatilho de revisão

Revisar se um consumidor precisar reler histórico longo, se houver análise em fluxo contínuo ou se a vazão sustentada passar de 500 eventos por segundo.
