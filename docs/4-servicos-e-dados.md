# 4 · Serviços e dados

## Bounded contexts

| Contexto | Linguagem própria | Time |
|---|---|---|
| Catálogo | Produto, categoria, preço, foto | Vitrine |
| Carrinho | Intenção de compra, sem reserva | Vitrine |
| Pedidos | Pedido, item com preço congelado, SAGA | Vendas |
| Estoque | Saldo, reserva, movimentação | Vendas |
| Pagamentos | Autorização, cancelamento | Vendas |
| Entrega | Remessa, rastreio | Pós-venda |
| Fiscal | Nota fiscal | Pós-venda |
| Notificações | Mensagem, canal, preferência | Pós-venda |

"Produto" no catálogo tem descrição e foto; no pedido é SKU com preço congelado; no estoque é saldo.

## Diagrama de contêineres

```mermaid
flowchart LR
  site([Site]) --> gw[API Gateway]
  app([Aplicativo]) --> gw
  mkt([Marketplace]) --> gw
  col([Coletores]) --> gw
  gw --> bff[BFF móvel]
  gw --> vit[Serviço Vitrine]
  gw --> nuc[Núcleo de vendas]
  bff --> vit
  bff --> nuc
  vit --> os[(Busca<br/>OpenSearch)]
  vit --> ddb[(Carrinho<br/>DynamoDB)]
  vit --> pgc[(Catálogo<br/>PostgreSQL)]
  nuc --> pgv[(Vendas<br/>PostgreSQL)]
  nuc -->|outbox| sns{{SNS FIFO}}
  sns --> q[[Filas SQS FIFO]]
  q --> pos[Pós-venda]
  pos --> pgp[(Pós-venda<br/>PostgreSQL)]
  nuc --> pag[Pagamento]
  nuc --> tr[Transportadora]
  pos --> nf[Emissor de NF]
  pos --> tr
```

## Dono de cada dado e persistência

| Dado | Dono | Persistência | Por quê |
|---|---|---|---|
| Produto, preço | Vitrine | PostgreSQL | Relações e edição controlada |
| Índice de busca | Vitrine | OpenSearch | Busca textual e filtros; reconstruível |
| Carrinho | Vitrine | DynamoDB com expiração | Acesso por chave, descartável |
| Fotos e miniaturas | Vitrine | S3 | Arquivos |
| Pedido, SAGA, outbox | Vendas | PostgreSQL | Transação entre estado e evento |
| Estoque | Vendas | PostgreSQL | Reserva atômica |
| Autorização (só o id) | Vendas | PostgreSQL | Dados do cartão ficam no provedor |
| Nota, remessa, inbox | Pós-venda | PostgreSQL | Histórico e unicidade |
| Cadastro do cliente | Vendas | PostgreSQL, esquema separado | Acesso restrito (LGPD) |

Nenhum serviço lê o banco de outro. Dentro do núcleo, cada módulo tem seu esquema.

## SAGA do fechamento de pedido

Orquestrada pelo módulo de Pedidos: há uma ordem obrigatória (reservar antes de cobrar) e é preciso responder "onde o pedido parou".

```mermaid
stateDiagram-v2
  [*] --> INICIADA
  INICIADA --> ESTOQUE_RESERVADO: reserva atômica
  INICIADA --> RECUSADA: sem estoque
  ESTOQUE_RESERVADO --> PAGAMENTO_AUTORIZADO: autorização
  ESTOQUE_RESERVADO --> COMPENSANDO: recusa, prazo ou disjuntor
  PAGAMENTO_AUTORIZADO --> CONFIRMADA: grava estado e outbox
  COMPENSANDO --> RECUSADA: compensações concluídas
  COMPENSANDO --> REQUER_INTERVENCAO: compensação falhou
  CONFIRMADA --> [*]
  RECUSADA --> [*]
  REQUER_INTERVENCAO --> [*]
```

| Passo | Compensação | Idempotente por |
|---|---|---|
| Reservar estoque | Liberar reserva | `pedidoId` |
| Autorizar pagamento | Cancelar autorização | `pedidoId` como chave no provedor |
| Confirmar e publicar | Não há; cancelamento é outro fluxo | `idEvento` |

Prazo estourado significa resultado **desconhecido**: a SAGA cancela a autorização mesmo sem saber se ela existiu. `REQUER_INTERVENCAO` gera alarme e entra em uma fila de trabalho do time de Vendas, com os passos pendentes.

## Prazo, nova tentativa e disjuntor

Valores iniciais, a calibrar com as latências reais dos provedores.

| Chamada | Prazo | Tentativas | Disjuntor | Se falhar |
|---|---|---|---|---|
| Pagamento | 3 s | 3, espera exponencial com variação | 3 falhas, reabre em 30 s | Compensa e informa o cliente |
| Frete (cotação) | 800 ms | 1 | 2 falhas, reabre em 30 s | Tabela de contingência |
| Despacho | 5 s | Pela fila | Por consumidor | Fica na fila; a compra não para |
| Nota fiscal | 10 s | Pela fila | Por consumidor | DLQ após 3 recebimentos |

A POC 2 usa prazos de décimos de segundo para a demonstração ser rápida. O disjuntor dela é por instância; com várias réplicas, cada uma abre o seu.

## CAP, CQRS e event sourcing

| Tema | Decisão | Consequência |
|---|---|---|
| CAP no estoque | Consistência: sem acesso ao banco primário, não vende | Uma falha do banco para o fechamento; Multi-AZ reduz a janela |
| CAP na vitrine | Disponibilidade: mostra dado com até 60 s de atraso | Um item pode aparecer disponível e ser recusado na reserva, antes do pagamento |
| CQRS | Só na vitrine: escrita no catálogo, leitura no índice | É preciso reconstruir o índice quando divergir |
| Event sourcing | Não | A tabela de SAGA e o histórico de status bastam; reconstruir estado por eventos custaria mais do que entrega aos times |

## Migração com estrangulador e chassi

| Etapa | Muda | Volta atrás |
|---|---|---|
| 0 | Gateway na frente da aplicação atual; correlação e métricas | Retirar o gateway |
| 1 | Vitrine com busca e carrinho próprios (ataca o incidente 1) | Rota volta à aplicação antiga |
| 2 | Pós-venda consome eventos publicados pela aplicação antiga por outbox | Desligar consumidores |
| 3 | Fechamento de pedido no núcleo novo, por percentual de clientes | Percentual volta a zero |
| 4 | Migrar o restante e desligar a aplicação antiga | Manter cópia do banco por um ciclo fiscal |

Cada etapa que move dados usa carga inicial, sincronização por eventos, comparação e só então troca de dono. Nas etapas 3 e 4, o estoque tem **um único** dono por vez, para não criar duas fontes de verdade.

**Chassi:** uma biblioteca interna com autenticação, correlação, log, métricas, verificações de saúde, prazos e disjuntor. Ela não carrega regra de negócio.

Decisão: [ADR-003](../adr/ADR-003-servicos-dados-e-saga.md).
