# 1 · Contexto e qualidade

## Situação

A Loja Aurora vende utilidades domésticas e pequenos eletrônicos há oito anos: 40 mil itens, 3 mil pedidos por dia em média, 28 mil no último dia de Black Friday, com pico de 120 pedidos por minuto (2 por segundo). São três times de cinco pessoas, sem time de infraestrutura. Uma aplicação única atende site, aplicativo e marketplace parceiro.

**Em escopo:** catálogo, carrinho, pedidos, pagamentos, estoque, entrega, nota fiscal e notificações.
**Fora de escopo:** recomendação de produtos, marketing e contabilidade.

## Diagrama de contexto

```mermaid
flowchart LR
  cliente([Cliente<br/>site e aplicativo])
  atend([Atendimento])
  log([Operação logística<br/>e coletores do CD])
  mkt([Marketplace parceiro])
  aurora[["Backend da Loja Aurora"]]
  pag[Provedor de pagamento]
  transp[Transportadora]
  nf[Emissor de nota fiscal]
  cliente -->|compra e acompanha| aurora
  atend -->|consulta e cancela| aurora
  log -->|separa, confere e expede| aurora
  mkt -->|envia pedidos, lê catálogo| aurora
  aurora -->|autoriza e cancela| pag
  aurora -->|cota frete e despacha| transp
  aurora -->|emite| nf
```

## Restrições

| Restrição | Consequência para a arquitetura |
|---|---|
| 15 pessoas, sem time de infraestrutura | Preferir serviços gerenciados e poucas unidades de implantação |
| Pico de 2 pedidos/s | O volume de pedidos é modesto; o problema do pico é a disputa por recursos, não a escala de escrita |
| LGPD | Dados pessoais só onde necessários; eventos e logs sem CPF, endereço ou nome |
| Dados do meio de pagamento ficam no provedor | O backend guarda apenas o identificador da autorização |
| Sistema em produção | Migração por etapas, sem parar as vendas |

## Cenários de qualidade

### CQ-1 · Pico

| Elemento | Descrição |
|---|---|
| Fonte | Clientes e marketplace |
| Estímulo | 120 pedidos por minuto, com navegação e busca simultâneas |
| Ambiente | Black Friday |
| Artefato | Catálogo/busca, carrinho e núcleo de vendas |
| Resposta | Todos continuam atendendo; uma carga de busca não degrada o fechamento |
| **Medida** | p95 de `GET` produto ≤ 300 ms; p95 de `POST /v1/pedidos` ≤ 800 ms; erros 5xx < 0,1% em 30 min a 180 pedidos/min (1,5 × o pico observado) |
| Verificação | Teste de carga antes de cada Black Friday. **Ainda não executado.** |

### CQ-2 · Estoque

| Elemento | Descrição |
|---|---|
| Fonte | Vários compradores |
| Estímulo | Disputa simultânea pelas últimas unidades de um item |
| Ambiente | Operação normal ou pico |
| Artefato | Módulo de estoque |
| Resposta | Só reserva o que existe; os demais recebem "sem estoque" antes de pagar |
| **Medida** | 0 pedidos confirmados sem saldo; 20 compradores para 5 unidades geram exatamente 5 reservas |
| Verificação | [POC 2](../poc/2-fechamento-de-pedido/evidencia.md), cenário 10 |

### CQ-3 · Contrato

| Elemento | Descrição |
|---|---|
| Fonte | Time de backend |
| Estímulo | Alteração de um campo da API de Pedidos |
| Ambiente | Versões antigas do aplicativo ainda instaladas |
| Artefato | `openapi.yaml` |
| Resposta | Mudança incompatível é barrada antes da publicação |
| **Medida** | 100% das remoções e renomeações de campo reprovam a esteira; nenhuma versão v1 é quebrada; aposentadoria de versão avisada com 6 meses |
| Verificação | [POC 1](../poc/1-api-de-pedidos/evidencia.md), "Evolução de contrato" |

### CQ-4 · Modificabilidade

| Elemento | Descrição |
|---|---|
| Fonte | Diretoria ou área de negócio |
| Estímulo | Troca ou inclusão de um provedor de pagamento ou transportadora |
| Ambiente | Desenvolvimento |
| Artefato | Adaptadores do núcleo de vendas |
| Resposta | Só o adaptador e sua configuração mudam; a regra de pedido não muda |
| **Medida** | 0 arquivos alterados na camada de domínio; entrega por um time em até 10 dias úteis |
| Verificação | Teste que impede o domínio de importar HTTP ou banco ([POC 1](../poc/1-api-de-pedidos/tests/test_api.py)). O prazo só se mede na primeira troca real. |

## Dos incidentes às decisões

| Incidente | Atributo | Onde é tratado |
|---|---|---|
| Página de produto lenta na Black Friday | Desempenho no pico | Vitrine com dados próprios (partes 4 e 7) |
| Clique duplo gerou dois pedidos | Efeito único | `Idempotency-Key` (parte 3), SAGA e inbox (partes 4 e 6) |
| 312 pedidos cancelados por falta de produto | Consistência do estoque | Reserva atômica (parte 4) |
| Compra parada 40 min pela transportadora | Disponibilidade | Disjuntor e frete de contingência (parte 4) |
| Aplicativo antigo deixou de exibir pedidos | Evolução de contrato | Regras de versão e verificação (parte 3) |
| Dois dias para achar a falha de um pedido | Rastreabilidade | Correlação, traces e SLO (parte 5) |
