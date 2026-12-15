# ADR-004 · Políticas como código, no gateway, no chassi e na esteira

- **Estado:** aceita
- **Data:** 2026-12-15
- **Parte:** [5 · Governança](../docs/5-governanca.md)

## Contexto

Três times publicam de forma independente. Uma falha de pedido levou dois dias para ser localizada. Não há equipe para revisão manual central.

## Forças

Consistência entre times · custo de operação · detecção rápida · autonomia.

## Alternativas

| Alternativa | Consistência | Operação | Detecção | Autonomia |
|---|---|---|---|---|
| Cada time define e documenta | Baixa | Baixa | Lenta | Alta |
| Comitê de revisão | Média | Alta em horas de pessoas | Só antes de publicar | Baixa |
| **Gateway gerenciado + chassi + verificações na esteira** | Alta | Média | Automática | Boa dentro das regras |
| Malha de serviços completa | Alta | Alta | Automática | Boa |

## Decisão

Gateway para autenticação, escopo, cota e correlação; chassi para autorização por objeto, logs, saúde e resiliência; sidecar só para mTLS interno; esteira para contrato, segredos, dependências e testes. Implantação automatizada, idêntica em todos os nós, com rollback por alarme. Código desativado é removido, não apenas desligado.

## Caso real: Knight Capital (a favor de implantação e controles automatizados)

Em 1º de agosto de 2012, um roteador de ordens com código antigo defeituoso, reativado por uma implantação incorreta, enviou mais de 4 milhões de ordens em 45 minutos ao tentar atender 212 pedidos, com perda superior a US$ 460 milhões. Cerca de 97 e-mails automáticos apontaram erro antes da abertura e ninguém agiu ([SEC](https://www.sec.gov/news/press-release/2013-222)).

**O que aproveitamos:** remover código morto, conferir que todas as instâncias têm a mesma versão, limitar o estrago automaticamente e transformar alerta em ação com dono.

## Consequências

- (+) Regra aplicada igual por todos, com evidência.
- (−) Gateway e chassi viram dependências comuns: exigem dono (um representante de cada time) e versionamento.
- (−) Sidecar adiciona configuração e consumo por tarefa.

Evidência: [POC 1](../poc/1-api-de-pedidos/evidencia.md).

## Gatilho de revisão

Revisar se houver mais de 8 serviços, se o mTLS por sidecar causar mais de um incidente por trimestre ou se surgir um segundo idioma de programação que o chassi não atenda.
