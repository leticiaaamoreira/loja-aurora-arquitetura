# 5 · Governança

## Restrição

Com 15 pessoas não há comitê que revise cada mudança. A regra precisa ser verificada por máquina, na esteira ou em execução.

## Identidade

| Quem | Fluxo | Escopos |
|---|---|---|
| Cliente (site, aplicativo) | Código de autorização com PKCE; JWT de 15 min | `pedidos:ler`, `pedidos:escrever` |
| Atendimento | OIDC corporativo com MFA | `atendimento:ler`, `atendimento:cancelar`, com auditoria |
| Marketplace | Credenciais de cliente + mTLS | `parceiro:pedidos`, `catalogo:ler` |
| Coletores | Credencial por dispositivo, revogável | `coletas:escrever` |

Chave de API serve só para identificar o consumidor na cota; não autentica. O serviço dono confere se o objeto pertence a quem pede.

## Limite de tráfego

Valores iniciais propostos.

| Consumidor | Sustentado | Rajada |
|---|---|---|
| Cliente, em `POST /pedidos` | 1/s | 5 |
| Cliente, leituras | 10/s | 30 |
| Marketplace | 10/s | 40 |
| Coletores, por dispositivo | 2 lotes/s | 10 |

Acima disso, 429 com `Retry-After`. O marketplace não consome a cota dos clientes.

## mTLS e segredos

- Parceiro → gateway: mTLS no domínio próprio do gateway.
- Entre serviços: mTLS por sidecar Envoy, certificados de uma autoridade privada com rotação automática. Malha de serviços completa fica de fora: seria operação demais.
- Segredos no AWS Secrets Manager, entregues à tarefa em execução. Nada no repositório; a POC 1 gera o par de chaves do JWT a cada execução.

## Onde fica cada política

| Política | Gateway | Serviço (chassi) | Sidecar | Esteira |
|---|:-:|:-:|:-:|:-:|
| Autenticação e escopo | ● | ● (repete) | | |
| Dono do objeto | | ● | | |
| Limite e cota | ● | | | |
| Correlação | ● (gera) | ● (propaga) | | |
| mTLS | ● (parceiro) | | ● (interno) | |
| Prazo, tentativa, disjuntor | | ● | | |
| Compatibilidade de contrato | | | | ● |
| Segredo no código | | | | ● |
| Dependência entre camadas | | | | ● |

## Gateway e BFF

O gateway trata o que é igual para todos e não contém regra de negócio. O BFF móvel, do time de Vitrine, monta as respostas das telas e absorve diferenças entre versões do aplicativo. O site usa as APIs direto; um BFF web só se justifica se suas telas passarem a exigir agregação própria.

## Catálogo e versionamento de serviços

| Serviço | Dono | Contrato | Versão | Criticidade |
|---|---|---|---|---|
| Núcleo de vendas | Time Vendas | `openapi.yaml`, `pedido-confirmado.yaml` | API v1, evento v1 | Alta |
| Vitrine | Time Vitrine | OpenAPI de catálogo (a escrever) | v1 | Alta |
| BFF móvel | Time Vitrine | OpenAPI do BFF (a escrever) | v1 | Alta |
| Pós-venda | Time Pós-venda | consome `PedidoConfirmado.v1` | — | Média |
| Miniaturas | Time Vitrine | evento do S3 | alias `producao` | Baixa |

Contrato usa versão maior no nome; implantação usa o hash do commit, imutável.

## Logs, métricas, traces e SLO

- **Log:** JSON com `correlacao`, serviço, evento e id do pedido; sem dado pessoal.
- **Correlação:** `X-Correlation-Id` nasce no gateway, segue nas chamadas e no campo `correlacaoId` do evento. Com ele, achar onde um pedido falhou vira uma consulta.
- **Métricas:** taxa, erro e duração por rota; profundidade e idade da fila; mensagens na DLQ; SAGAs em `REQUER_INTERVENCAO`; estado dos disjuntores.
- **Traces:** OpenTelemetry com AWS X-Ray; 100% dos erros, 10% do restante.

| SLO (janela de 30 dias) | Objetivo | Alarme |
|---|---|---|
| Disponibilidade de `POST /pedidos` | 99,9% (43 min de orçamento) | Consumo rápido do orçamento |
| p95 de `POST /pedidos` | ≤ 800 ms | 10 min acima |
| Pedido confirmado ou recusado em até 10 s | 99% | Queda abaixo do alvo |
| Nota emitida em até 5 min | 99% | Idade da fila > 5 min |
| DLQ e `REQUER_INTERVENCAO` | 0 sem dono | Qualquer ocorrência |

Orçamento esgotado suspende entregas que não sejam correção até a recuperação.

**Evidência:** a POC 1 demonstra 401, 403, 429, escopo, dono do objeto e correlação. mTLS, traces e SLO são projeto, não foram executados.

Decisão: [ADR-004](../adr/ADR-004-governanca.md).
