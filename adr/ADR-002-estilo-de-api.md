# ADR-002 · REST com OpenAPI e evolução somente aditiva

- **Estado:** aceita
- **Data:** 2026-12-15
- **Parte:** [3 · APIs e integrações](../docs/3-apis-e-integracoes.md)

## Contexto

Site, aplicativo, marketplace, atendimento e coletores consomem o backend. Versões antigas do aplicativo continuam instaladas, e uma renomeação de campo já as quebrou.

## Forças

Compatibilidade com clientes antigos · facilidade para o parceiro · verificação automática do contrato · esforço dos times.

## Alternativas

| Alternativa | Compatibilidade | Parceiro | Verificação | Esforço |
|---|---|---|---|---|
| **REST + OpenAPI** | Regras de versão claras | Alta | Boa | Baixo |
| GraphQL | Depreciação por campo | Média | Boa | Médio a alto |
| gRPC | Boa com Protobuf | Baixa | Boa | Médio |
| REST sem contrato formal | Depende de disciplina | Média | Nenhuma | Baixo no começo |

WebSocket não é alternativa para o mesmo problema; foi descartado por não haver necessidade de envio em tempo real.

## Decisão

REST com OpenAPI 3.1 no repositório, erros em `problem+json`, `Idempotency-Key` obrigatória na criação, mudanças aditivas dentro de `v1`, BFF para o aplicativo e verificação de compatibilidade na esteira.

## Caso real: API do Twitter (a favor de uma política explícita)

Em fevereiro de 2023 o Twitter anunciou o fim do acesso gratuito à API com cerca de uma semana de aviso ([TechCrunch](https://techcrunch.com/2023/02/01/twitter-to-end-free-access-to-its-api)), afetando aplicações de terceiros.

**O que aproveitamos:** contrato de API inclui prazo e condições de mudança, não só formato. Para o marketplace: 6 meses de aviso e versões em paralelo. **Limite da analogia:** foi uma mudança comercial em uma plataforma aberta; a Loja tem um parceiro, e o problema que já ocorreu foi técnico.

## Consequências

- (+) O parceiro integra com ferramentas comuns; quebra de contrato aparece antes da publicação.
- (−) Manter duas versões custa; o BFF é mais um componente.
- (−) Alguns campos ruins permanecem até a próxima versão maior.

Evidência: [POC 1](../poc/1-api-de-pedidos/evidencia.md).

## Gatilho de revisão

Revisar se as telas do aplicativo exigirem mais de 4 chamadas mesmo com o BFF, se houver mais de 3 parceiros com necessidades de dados divergentes, ou se o status precisar chegar em menos de 2 s ao cliente.
