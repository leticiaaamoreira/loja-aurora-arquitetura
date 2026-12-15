# 3 · APIs e integrações

## Tipos de API por consumidor

| Consumidor | Tipo de API | Forma | Autenticação |
|---|---|---|---|
| Site | Web | REST pelo gateway | OAuth 2.0, código de autorização com PKCE |
| Aplicativo | Móvel | REST por um BFF próprio | Idem |
| Atendimento | Web interna | REST com escopos de atendimento | OIDC corporativo |
| Marketplace parceiro | Parceiro / multicanal | REST pública versionada, cota própria | Credenciais de cliente e mTLS |
| Coletores do centro de distribuição | Dispositivos (IoT) | REST em lote, com fila local no coletor | Credencial por dispositivo |
| Pagamento, transportadora, nota fiscal | Integração de saída | Adaptador por provedor; webhooks na entrada | Segredo do provedor; assinatura do webhook |
| Pós-venda (interno) | Integração interna | Eventos (parte 6) | Permissão de fila |

**Coletores.** A rede do galpão falha. Cada leitura recebe no coletor um `idLeitura`; o envio é `POST /v1/coletas` em lotes, repetido até confirmar, e o servidor descarta `idLeitura` repetido. MQTT daria conexão permanente, mas exigiria mais um broker para um volume que o lote atende. Rever se a operação precisar enviar comandos ao coletor em menos de 1 s. Este endpoint não faz parte do contrato de Pedidos e não foi implementado.

## Estilo

| Estilo | A favor | Contra, neste caso | Decisão |
|---|---|---|---|
| **REST + OpenAPI** | Semântica HTTP, cache, parceiros conhecem, contrato verificável | Pode exigir várias chamadas na tela do aplicativo | **Adotado** |
| gRPC | Contrato forte, baixa latência | Parceiro e navegador precisam de tradução; há poucas chamadas internas | Não |
| GraphQL | Cliente escolhe os campos | Cache, limite por custo e autorização por campo pesam para 3 times | Não; o BFF resolve a tela |
| WebSocket | Servidor envia na hora | Status de pedido muda poucas vezes; notificação e consulta bastam | Não |

Ver [ADR-002](../adr/ADR-002-estilo-de-api.md).

## Contrato da API de Pedidos

[`openapi.yaml`](openapi.yaml) (OpenAPI 3.1).

| Operação | Sucesso | Observação |
|---|---|---|
| `POST /pedidos` | 201 | Exige `Idempotency-Key`; o preço vem do catálogo |
| `GET /pedidos` | 200 | Somente do cliente do token |
| `GET /pedidos/{pedidoId}` | 200 | 403 para pedido de outro cliente |
| `POST /pedidos/{pedidoId}/cancelamento` | 200 | 409 fora dos estados canceláveis |

A criação responde com o estado `recebido`; a confirmação é assíncrona e o cliente consulta o pedido ou recebe a notificação.

## Mapa de erros

Formato `application/problem+json` (RFC 9457), com `codigo` estável para máquina e `correlacaoId` para o atendimento.

| Status | `codigo` | Quando | O cliente deve |
|---|---|---|---|
| 400 | `requisicao_invalida` | Corpo ou cabeçalho fora do formato | Corrigir; não repetir |
| 401 | `nao_autenticado` | Token ausente, inválido ou vencido | Renovar o token |
| 403 | `escopo_insuficiente` | Token sem o escopo | Não repetir |
| 403 | `pedido_de_outro_cliente` | Pedido não pertence ao token | Não repetir |
| 404 | `pedido_nao_encontrado` | Identificador inexistente | Não repetir |
| 409 | `pedido_nao_cancelavel` | Estado não permite | Consultar o pedido |
| 422 | `chave_reutilizada` | Mesma chave, corpo diferente | Gerar nova chave para nova intenção |
| 422 | `sku_desconhecido`, `quantidade_invalida`, `item_repetido`, `pedido_sem_itens`, `itens_demais` | Regra de pedido | Corrigir o pedido |
| 429 | `limite_excedido` | Cota do consumidor | Esperar `Retry-After` |
| 503 | `api_indisponivel` | Falha transitória | Repetir com espera, **mesma** chave |

O 403 para pedido alheio revela que o identificador existe. O risco é baixo porque o id é um UUID aleatório; se o atendimento ou o parceiro passarem a usar números sequenciais, trocar por 404.

## Evolução do contrato

1. Dentro de `v1`, só mudanças aditivas: campo opcional, operação nova, valor novo de status.
2. Clientes ignoram campos e valores desconhecidos.
3. Renomear é criar o campo novo, manter o antigo, medir o uso e só então remover em `v2`.
4. `v2` convive com `v1` por pelo menos 6 meses, com cabeçalhos `Deprecation` e `Sunset` e aviso ao parceiro.
5. A esteira compara o contrato novo com o publicado ([`compatibilidade.py`](../poc/1-api-de-pedidos/compatibilidade.py)) e valida respostas reais contra ele.

A verificação cobre operações, respostas, campos, tipos e obrigatoriedade do primeiro nível de cada esquema. Não cobre restrições como `maxLength`; para produção, avaliar uma ferramenta dedicada de comparação de OpenAPI.

## Adaptadores de pagamento e transportadora

O domínio define a porta; cada provedor é um adaptador que traduz nomes, erros e prazos.

```mermaid
flowchart LR
  saga[SAGA de pedido] --> pp{{PortaDePagamento<br/>autorizar · cancelar}}
  saga --> pf{{PortaDeFrete<br/>cotar}}
  pp --> a1[Adaptador do provedor atual]
  pf --> a2[Adaptador da transportadora]
  pf --> a3[Tabela de contingência]
```

| Porta | Regra do adaptador |
|---|---|
| Pagamento | Envia o id do pedido como chave de idempotência; separa recusa (definitiva) de falha (transitória); nunca recebe nem guarda dados do cartão |
| Frete | Prazo curto; na falha, usa a tabela de contingência e marca o pedido para recálculo interno |
| Webhooks | Confere assinatura, grava o evento recebido e responde 2xx; processa depois |

A [POC 2](../poc/2-fechamento-de-pedido/) implementa os dois com simuladores.

## Plataforma de APIs

Gateway gerenciado (Amazon API Gateway) para autenticação, cotas e mTLS do parceiro; contratos no repositório como fonte do catálogo e do portal do parceiro; ambiente de testes para o marketplace; painel de uso por consumidor e versão. A POC 1 reproduz as políticas com um gateway próprio em Python para poder rodar sem conta na nuvem.

Decisão: [ADR-002](../adr/ADR-002-estilo-de-api.md).
