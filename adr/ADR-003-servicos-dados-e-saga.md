# ADR-003 · Três unidades de serviço, dados com dono e SAGA orquestrada

- **Estado:** aceita
- **Data:** 2026-12-15
- **Parte:** [4 · Serviços e dados](../docs/4-servicos-e-dados.md)
- **Relação:** detalha a evolução prevista no [ADR-001](ADR-001-estilo-inicial.md); não o substitui.

## Contexto

A vitrine compete com o fechamento pelo mesmo banco; o pagamento é externo e não participa de transação local; a nota fiscal não pode atrasar a compra.

## Forças

Isolamento no pico · consistência do estoque · operação com 15 pessoas · autonomia dos times.

## Alternativas

| Alternativa | Isolamento | Consistência | Operação | Autonomia |
|---|---|---|---|---|
| Um monólito e um banco, com réplicas de leitura | Parcial | Alta | Baixa | Baixa |
| **Vitrine, Núcleo de vendas e Pós-venda (mais o BFF)** | Alto onde dói | Alta no núcleo | Média | Um serviço principal por time |
| Um serviço por capacidade (8 ou mais) | Alto | Distribuída entre estoque e pedido | Alta | Alta, com mais coordenação |

Para o fechamento: transação distribuída (o provedor não participa), coreografia por eventos (difícil saber onde parou) ou **orquestração**.

## Decisão

Três serviços de negócio, cada um dono dos seus dados. Pedidos, estoque e pagamentos ficam juntos. SAGA orquestrada com estado persistido, compensações, outbox e estado `REQUER_INTERVENCAO`. Migração por estrangulador.

## Caso real: Netflix (a favor de migrar por etapas, contra copiar o destino)

Após uma corrupção de banco em agosto de 2008 parar os envios por três dias, a Netflix migrou para a nuvem e para centenas de microsserviços, concluindo em janeiro de 2016 ([Netflix](https://about.netflix.com/en/news/completing-the-netflix-cloud-migration)).

**O que aproveitamos:** separar o que compartilha um ponto de falha, gradualmente. **O que não copiamos:** centenas de serviços; a escala e o número de pessoas são outros.

## Consequências

- (+) Pico de busca não consome o banco de vendas; falha do pós-venda não para a compra.
- (+) Há um lugar para consultar o estado de cada pedido.
- (−) Dados duplicados entre vitrine e vendas, com atraso de até 60 s.
- (−) O time de Vendas mantém o orquestrador e a fila de intervenção.

Evidência: [POC 2](../poc/2-fechamento-de-pedido/evidencia.md).

## Gatilho de revisão

Revisar se Vendas passar de 8 pessoas ou se dividir, se estoque precisar ser usado por canais que não passam por pedido (loja física), ou se mais de 0,1% dos pedidos terminarem em `REQUER_INTERVENCAO` em um mês.
