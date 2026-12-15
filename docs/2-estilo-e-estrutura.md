# 2 · Estilo e estrutura

## Restrição

Três times pequenos, sem time de infraestrutura, precisam separar as capacidades que hoje disputam o mesmo banco sem assumir de uma vez o custo operacional de muitos serviços.

## Alternativas para o estilo inicial

| Força | Camadas | Microkernel | **Monólito modular** |
|---|---|---|---|
| Fronteiras entre capacidades de negócio | Fracas: separa por técnica | Boas só para extensões de um núcleo | Boas: um módulo por capacidade |
| Operação com 15 pessoas | Simples | Média: ciclo de vida de plugins | Simples |
| Extrair um serviço depois | Difícil | Difícil para o núcleo | Direto, se cada módulo tiver seus dados |
| Transação entre pedido e estoque | Local | Local | Local |
| Adequação ao problema | Não impede o acoplamento atual | A Loja não vende extensões; há poucas variações | Ataca o acoplamento sem distribuir tudo |

**Escolha:** monólito modular, com camadas **dentro** de cada módulo (API → aplicação → domínio ← infraestrutura). Ver [ADR-001](../adr/ADR-001-estilo-inicial.md).

A ideia do microkernel aparece apenas nos adaptadores de pagamento e transportadora (parte 3), onde de fato há variação.

## Diagrama de módulos

```mermaid
flowchart TB
  subgraph nucleo[Núcleo de vendas]
    pedidos[Pedidos] --> estoque[Estoque]
    pedidos --> pagamentos[Pagamentos]
    pedidos --> entregaPorta[Porta de frete]
  end
  subgraph vitrine[Vitrine]
    catalogo[Catálogo e busca]
    carrinho[Carrinho]
    importacao[Importação do fornecedor]
    importacao --> catalogo
  end
  subgraph posvenda[Pós-venda]
    entrega[Entrega]
    fiscal[Nota fiscal]
    notif[Notificações]
  end
  vitrine -- API --> nucleo
  nucleo -- eventos --> posvenda
  estoque -- evento EstoqueAlterado --> catalogo
```

Os três agrupamentos correspondem aos três times e viram unidades de implantação na parte 4.

**Regras de dependência**, verificadas na esteira:

1. Um módulo só usa outro pela interface pública, nunca pelas tabelas.
2. O domínio não importa framework, banco nem HTTP.
3. Não há dependência circular entre módulos.

A POC 1 verifica a regra 2 com um teste. As regras 1 e 3 ainda não têm verificação automática.

## Importação do catálogo do fornecedor como pipes and filters

```mermaid
flowchart LR
  arq[(Arquivo do fornecedor<br/>no armazenamento)] --> ler[1 Ler<br/>uma linha por vez]
  ler --> val[2 Validar<br/>campos e tipos]
  val --> norm[3 Normalizar<br/>unidades, categorias]
  norm --> dedup[4 Comparar<br/>com o catálogo atual]
  dedup --> pub[5 Gravar e publicar<br/>ProdutoAlterado]
  val -. linha rejeitada .-> quar[(Quarentena<br/>com o motivo)]
  norm -. categoria desconhecida .-> quar
```

| Filtro | Entrada → saída | Falha |
|---|---|---|
| Ler | arquivo → registros brutos | Arquivo ilegível encerra o lote e avisa o time |
| Validar | registro bruto → registro tipado | Linha vai para a quarentena; o lote continua |
| Normalizar | registro tipado → produto canônico | Idem |
| Comparar | produto canônico → só o que mudou | Sem efeito colateral |
| Gravar e publicar | mudança → catálogo e evento | Gravação por SKU, idempotente |

**Consequência:** cada filtro é testado isoladamente e um formato novo de fornecedor troca só o primeiro. O lote não é uma transação: parte dele pode estar publicada quando outra falha, o que é aceitável para catálogo e não seria para pedido.

**Gatilho:** para 40 mil itens, um processo sequencial basta. Separar filtros em filas só se a importação não couber na janela noturna.

**Evidência:** este pipeline é projeto, não foi implementado em POC.

Decisão: [ADR-001](../adr/ADR-001-estilo-inicial.md).
