# Loja Aurora - arquitetura do backend

Nova arquitetura do backend que atende site, aplicativo e marketplace parceiro.

**Resumo:** três serviços com dados próprios (Vitrine, Núcleo de vendas, Pós-venda) e um BFF móvel, REST com contrato versionado, SAGA orquestrada no fechamento, eventos em SNS/SQS FIFO, contêineres gerenciados na AWS.

## Documento

1. [Contexto e qualidade](docs/1-contexto-e-qualidade.md)
2. [Estilo e estrutura](docs/2-estilo-e-estrutura.md)
3. [APIs e integrações](docs/3-apis-e-integracoes.md) · [openapi.yaml](docs/openapi.yaml)
4. [Serviços e dados](docs/4-servicos-e-dados.md)
5. [Governança](docs/5-governanca.md)
6. [Eventos](docs/6-eventos.md) · [pedido-confirmado.yaml](docs/pedido-confirmado.yaml)
7. [Nuvem e implantação](docs/7-nuvem-e-implantacao.md)

## Decisões

| ADR | Decisão | Caso real |
|---|---|---|
| [001](adr/ADR-001-estilo-inicial.md) | Monólito modular como estilo inicial | Prime Video |
| [002](adr/ADR-002-estilo-de-api.md) | REST com OpenAPI | Twitter |
| [003](adr/ADR-003-servicos-dados-e-saga.md) | Três serviços e SAGA orquestrada | Netflix |
| [004](adr/ADR-004-governanca.md) | Políticas como código | Knight Capital |
| [005](adr/ADR-005-mensageria.md) | SNS e SQS FIFO | LinkedIn |
| [006](adr/ADR-006-nuvem-e-execucao.md) | Fargate e Lambda | iFood |

## Provas de conceito

| POC | Instruções | Saída |
|---|---|---|
| 1 · API de Pedidos | [README](poc/1-api-de-pedidos/README.md) | [evidência](poc/1-api-de-pedidos/evidencia.md) |
| 2 · Fechamento de pedido | [README](poc/2-fechamento-de-pedido/README.md) | [evidência](poc/2-fechamento-de-pedido/evidencia.md) |
| 3 · Implantação (opção B) | [README](poc/3-implantacao/README.md) | [evidência](poc/3-implantacao/evidencia.md) |

## O que ainda não foi verificado

Teste de carga, mTLS, traces, SLO, importação do catálogo, coletores e implantação em conta AWS são projeto. A opção em contêiner da POC 3 não foi executada.

Pendências desta versão: a evidência da POC 3, a renderização dos diagramas Mermaid, a validação do AsyncAPI e a conferência automática dos links.
