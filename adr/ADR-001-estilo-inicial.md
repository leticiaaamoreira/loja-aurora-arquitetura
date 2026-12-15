# ADR-001 · Monólito modular como estilo inicial

- **Estado:** aceita
- **Data:** 2026-12-15
- **Parte:** [2 · Estilo e estrutura](../docs/2-estilo-e-estrutura.md)

## Contexto

Uma aplicação única atende três canais. Busca, carrinho e pedido disputam o mesmo banco. Há três times de cinco pessoas e nenhum de infraestrutura. O pico de pedidos é de 2 por segundo.

## Forças

Isolamento entre capacidades · custo de operação · consistência entre pedido e estoque · possibilidade de extrair serviços depois.

## Alternativas

| Alternativa | Isolamento | Operação | Consistência | Extração |
|---|---|---|---|---|
| Camadas | Baixo | Baixa | Transação local | Difícil |
| Microkernel | Só das extensões | Média | Local | Difícil |
| **Monólito modular** | Médio a alto | Baixa | Local | Facilitada |
| Microsserviços desde o início | Alto | Alta | SAGA em tudo | Já feita |

## Decisão

Começar como monólito modular, com um módulo por capacidade, dados separados por módulo e camadas dentro de cada um. A separação em unidades de implantação segue o [ADR-003](ADR-003-servicos-dados-e-saga.md), apenas onde houver força que a justifique.

## Caso real: Prime Video (a favor)

Um time do Prime Video levou um serviço de monitoramento de qualidade de vídeo, distribuído em Step Functions e Lambda, para um único processo em ECS. O desenho distribuído encontrava limite de escala por volta de 5% da carga esperada, com alto custo de passar dados entre componentes; a mudança reduziu o custo em 90% ([The New Stack](https://thenewstack.io/return-of-the-monolith-amazon-dumps-microservices-for-video-monitoring/)).

**O que aproveitamos:** distribuir tem custo, que precisa ser pago por um benefício concreto. **Limite da analogia:** era um serviço de um time, com tráfego intenso entre etapas, e não a Amazon inteira nem uma loja. O caso não prova que monólito é sempre melhor.

## Consequências

- (+) Uma transação entre pedido e reserva; uma esteira no começo.
- (−) Implantação conjunta e um só ponto de falha para o que ficar junto.
- (−) Sem verificação automática, as fronteiras se desfazem.

## Gatilho de revisão

Revisar se um módulo precisar escalar ou implantar em ritmo diferente dos demais, se dois times passarem a se bloquear mais de duas vezes por mês na mesma implantação, ou se uma falha de um módulo derrubar os outros.
