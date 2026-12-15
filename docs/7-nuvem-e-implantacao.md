# 7 · Nuvem e implantação

## Modelo de execução por serviço

| Componente | Execução | Por quê |
|---|---|---|
| Núcleo de vendas | Contêiner em ECS Fargate, 2 a 6 tarefas | Sempre ativo, latência previsível |
| Vitrine | ECS Fargate, 2 a 10 tarefas | Varia muito com a navegação |
| BFF móvel | ECS Fargate, 2 a 6 tarefas | Idem |
| Pós-venda | ECS Fargate, 2 tarefas, escala pela fila | Consumidores contínuos |
| Miniaturas | Lambda acionada por fila | Esporádica e isolada |
| Bancos, busca, filas, gateway | Serviços gerenciados | Sem time de infraestrutura |

Ver [ADR-006](../adr/ADR-006-nuvem-e-execucao.md).

## Regiões e zonas

Uma região, `sa-east-1` (clientes e dados no Brasil), com tarefas em pelo menos duas zonas e PostgreSQL Multi-AZ. Segunda região não: o custo e a complexidade superam o risco aceito. Metas propostas para perda da região: RPO 1 h (cópia dos backups em outra região) e RTO 8 h (recriação por código). A diretoria precisa confirmar essas metas.

Verificações: **vitalidade** reinicia a tarefa travada e não consulta dependências; **prontidão** retira do balanceador quem não alcança o próprio banco. Falha da transportadora não derruba nenhuma das duas.

## Doze fatores

| Fator | Aplicação |
|---|---|
| 1 Base de código | Um repositório por serviço, muitas implantações |
| 2 Dependências | Versões fixadas e imagem reproduzível |
| 3 Configuração | Variáveis de ambiente; segredos no Secrets Manager |
| 4 Serviços de apoio | Banco e fila anexados por configuração |
| 5 Build, release, run | Imagem construída uma vez e promovida |
| 6 Processos | Sem estado local; limite de tráfego fica no gateway |
| 7 Vínculo de porta | Cada serviço expõe sua porta |
| 8 Concorrência | Mais tarefas, não tarefas maiores |
| 9 Descartabilidade | Partida rápida; no encerramento, termina o que está em andamento |
| 10 Paridade | Mesma imagem e mesma IaC em todos os ambientes |
| 11 Logs | Saída padrão, coletados pela plataforma |
| 12 Administração | Migrações como tarefas avulsas da mesma imagem |

## Capacidade para 120 pedidos por minuto

Premissas **a validar** com as métricas atuais; meta de projeto de 360/min (3 × o pico observado).

| Grandeza | Cálculo | Resultado |
|---|---|---|
| Pico observado | 120 ÷ 60 | 2 pedidos/s |
| Meta de projeto | 3 × | 6 pedidos/s |
| SAGAs simultâneas (p95 de 3 s) | 6 × 3 (lei de Little) | 18 |
| Transações de escrita (≈10 por pedido) | 6 × 10 | 60/s |
| Mensagens entregues (3 filas) | 6 × 3 | 18/s |
| Leituras da vitrine (premissa: 500 por pedido) | 6 × 500 | 3.000/s antes do cache |

O gargalo provável é a leitura, não o pedido: por isso a vitrine tem dados próprios e cache na CDN. Com 2 tarefas de 1 vCPU no núcleo há folga aparente, a confirmar no teste de carga. Antes da Black Friday, elevar o mínimo de tarefas: a escala reativa leva minutos.

## Esteira e infraestrutura como código

```mermaid
flowchart LR
  c[Commit] --> t[Testes e contratos] --> b[Imagem e varredura] --> h[Homologação<br/>por IaC] --> k[Canário 10%] --> p[100%]
  k -. alarme .-> r[Rollback automático]
```

Toda a infraestrutura em CloudFormation/SAM, com revisão por pull request. Este repositório tem o [fluxo de testes](../.github/workflows/ci.yml) e o [template da função](../poc/3-implantacao/template.yaml); a implantação em conta AWS não foi feita.

## Rollout e rollback

| | Contêiner | Função |
|---|---|---|
| Rollout | Canário 10% por 10 min no ECS | Alias com peso |
| Gatilho | 5xx > 1%, p95 acima do SLO ou DLQ crescendo | Erros ou DLQ |
| Rollback | Voltar à definição de tarefa anterior | Mover o alias |
| Banco | Expandir e contrair: a versão anterior continua funcionando | — |

A [POC 3](../poc/3-implantacao/evidencia.md) segue a **opção B** (função) e demonstra miniatura, DLQ, rollout e rollback por alias. A opção A (contêineres) não foi executada.

## Custo

Só computação contínua no mínimo de tarefas, com preços de Linux/x86 em **us-east-1** derivados da [página do Fargate](https://aws.amazon.com/fargate/pricing/) (US$ 0,0405 por vCPU-hora; US$ 0,00445 por GB-hora). `sa-east-1` costuma ser mais cara; refazer na calculadora antes de aprovar.

| Item | Quantidade | US$/mês (730 h) |
|---|---|---|
| vCPU (núcleo 2, vitrine 2, BFF 1, pós-venda 1) | 6 | ≈ 177 |
| Memória | 12 GB | ≈ 39 |
| **Total de tarefas mínimas** | | **≈ 216** |

Não estão estimados banco Multi-AZ, OpenSearch, NAT, logs, gateway e transferência, que tendem a pesar mais que as tarefas.

## Lock-in

| Dependência | Custo de sair | Proteção |
|---|---|---|
| Contêiner no Fargate | Baixo | Imagem padrão |
| PostgreSQL gerenciado | Baixo | Padrão aberto |
| SNS/SQS | Médio | Porta de mensageria; contrato AsyncAPI |
| Lambda | Médio | Lógica separada do `lambda_handler` |
| DynamoDB (carrinho) | Médio | Dado descartável |
| API Gateway, IAM | Médio | Contratos OpenAPI e OAuth padrão |

Aceita-se lock-in moderado em troca de não operar infraestrutura.

## Os seis Rs

| Parte atual | Estratégia | Observação |
|---|---|---|
| Fechamento de pedido, estoque | Refactor | Origem de três incidentes |
| Catálogo, busca, carrinho | Refactor | Separar dados |
| Pós-venda | Replatform e refatoração dos consumidores | Passa a reagir a eventos |
| Cadastro e telas internas de baixo uso | Rehost temporário | Migram na etapa 4 |
| Envio de e-mail e notificações | Repurchase | Serviço pronto |
| Relatórios sem uso | Retire | Confirmar por log de acesso |
| Emissor de nota, provedor de pagamento | Retain | São externos; só ganham adaptador |

Decisão: [ADR-006](../adr/ADR-006-nuvem-e-execucao.md).
