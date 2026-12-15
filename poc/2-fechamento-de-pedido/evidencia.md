# Evidência

Saída copiada do terminal em 15/12/2026 19:56 -03, em ambiente virtual novo, com Python 3.13.18 no Linux.

```text
$ python -m pytest -q
.....                                                                    [100%]
5 passed in 1.52s
[código de saída: 0]
```

```text
$ python demo.py

=== 1. Caminho feliz: pedido -> estoque -> pagamento -> evento -> nota fiscal ===
  {"correlacao": "demo-correlacao-0001", "evento": "saga", "pedido": "6ee7b59c", "estado": "INICIADA"}
  {"correlacao": "demo-correlacao-0001", "evento": "saga", "pedido": "6ee7b59c", "estado": "ESTOQUE_RESERVADO"}
  {"correlacao": "demo-correlacao-0001", "evento": "saga", "pedido": "6ee7b59c", "estado": "PAGAMENTO_AUTORIZADO"}
  {"correlacao": "demo-correlacao-0001", "evento": "saga", "pedido": "6ee7b59c", "estado": "CONFIRMADA"}
  [OK] SAGA confirmada
  {"correlacao": "demo-correlacao-0001", "evento": "nota-fiscal: efeito executado", "pedido": "6ee7b59c"}
  {"correlacao": "demo-correlacao-0001", "evento": "notificacoes: efeito executado", "pedido": "6ee7b59c"}
  [OK] uma nota fiscal e uma notificação

=== 2. Clique duplo: SAGA iniciada duas vezes para o mesmo pedido ===
  [OK] nenhuma nova autorização de pagamento

=== 3. Pagamento recusado: estoque liberado ===
  {"correlacao": "corr-recusa-0001", "evento": "saga", "pedido": "3a493821", "estado": "INICIADA"}
  {"correlacao": "corr-recusa-0001", "evento": "saga", "pedido": "3a493821", "estado": "ESTOQUE_RESERVADO"}
  {"correlacao": "corr-recusa-0001", "evento": "saga", "pedido": "3a493821", "estado": "COMPENSANDO"}
  {"correlacao": "corr-recusa-0001", "evento": "compensado", "passo": "liberar_estoque"}
  {"correlacao": "corr-recusa-0001", "evento": "saga", "pedido": "3a493821", "estado": "RECUSADA"}
  [OK] SAGA recusada
  estoque PANELA-24: antes=10 depois=10
  [OK] estoque voltou ao valor inicial

=== 4. Provedor lento: prazo, nova tentativa e disjuntor aberto ===
  {"correlacao": "corr-lento-0001", "evento": "saga", "pedido": "bbca7a24", "estado": "INICIADA"}
  {"correlacao": "corr-lento-0001", "evento": "saga", "pedido": "bbca7a24", "estado": "ESTOQUE_RESERVADO"}
  {"correlacao": "corr-lento-0001", "evento": "tentativa_falhou", "numero": 1, "erro": "sem resposta em 0.2s", "disjuntor": "fechado"}
  {"correlacao": "corr-lento-0001", "evento": "tentativa_falhou", "numero": 2, "erro": "sem resposta em 0.2s", "disjuntor": "fechado"}
  {"correlacao": "corr-lento-0001", "evento": "tentativa_falhou", "numero": 3, "erro": "sem resposta em 0.2s", "disjuntor": "aberto"}
  {"correlacao": "corr-lento-0001", "evento": "saga", "pedido": "bbca7a24", "estado": "COMPENSANDO"}
  {"correlacao": "corr-lento-0001", "evento": "compensado", "passo": "cancelar_pagamento"}
  {"correlacao": "corr-lento-0001", "evento": "compensado", "passo": "liberar_estoque"}
  {"correlacao": "corr-lento-0001", "evento": "saga", "pedido": "bbca7a24", "estado": "RECUSADA"}
  [OK] primeiro pedido recusado após 3 tentativas
  [OK] disjuntor aberto
  [OK] autorização de resultado desconhecido foi cancelada
  {"correlacao": "corr-lento-0002", "evento": "saga", "pedido": "39338601", "estado": "INICIADA"}
  {"correlacao": "corr-lento-0002", "evento": "saga", "pedido": "39338601", "estado": "ESTOQUE_RESERVADO"}
  {"correlacao": "corr-lento-0002", "evento": "saga", "pedido": "39338601", "estado": "COMPENSANDO"}
  {"correlacao": "corr-lento-0002", "evento": "compensado", "passo": "cancelar_pagamento"}
  {"correlacao": "corr-lento-0002", "evento": "compensado", "passo": "liberar_estoque"}
  {"correlacao": "corr-lento-0002", "evento": "saga", "pedido": "39338601", "estado": "RECUSADA"}
  motivo: disjuntor do pagamento aberto
  [OK] com o disjuntor aberto o provedor não é chamado
  após a espera: disjuntor meio-aberto
  {"correlacao": "corr-lento-0003", "evento": "saga", "pedido": "c0991b9c", "estado": "INICIADA"}
  {"correlacao": "corr-lento-0003", "evento": "saga", "pedido": "c0991b9c", "estado": "ESTOQUE_RESERVADO"}
  {"correlacao": "corr-lento-0003", "evento": "saga", "pedido": "c0991b9c", "estado": "PAGAMENTO_AUTORIZADO"}
  {"correlacao": "corr-lento-0003", "evento": "saga", "pedido": "c0991b9c", "estado": "CONFIRMADA"}
  [OK] chamada de teste confirma o pedido
  [OK] disjuntor fechado

=== 5. Compensação falha: requer_intervencao ===
  {"correlacao": "corr-intervir-0001", "evento": "saga", "pedido": "0e132ce4", "estado": "INICIADA"}
  {"correlacao": "corr-intervir-0001", "evento": "saga", "pedido": "0e132ce4", "estado": "ESTOQUE_RESERVADO"}
  {"correlacao": "corr-intervir-0001", "evento": "saga", "pedido": "0e132ce4", "estado": "COMPENSANDO"}
  {"correlacao": "corr-intervir-0001", "evento": "compensacao_falhou", "passo": "liberar_estoque", "numero": 1, "erro": "estoque indisponível"}
  {"correlacao": "corr-intervir-0001", "evento": "compensacao_falhou", "passo": "liberar_estoque", "numero": 2, "erro": "estoque indisponível"}
  {"correlacao": "corr-intervir-0001", "evento": "compensacao_falhou", "passo": "liberar_estoque", "numero": 3, "erro": "estoque indisponível"}
  {"correlacao": "corr-intervir-0001", "evento": "saga", "pedido": "0e132ce4", "estado": "REQUER_INTERVENCAO"}
  [OK] estado REQUER_INTERVENCAO
  passos pendentes: ['liberar_estoque']

=== 6. Mensagem repetida: uma só nota fiscal ===
  {"correlacao": "corr-repetida-0001", "evento": "saga", "pedido": "a00e75aa", "estado": "INICIADA"}
  {"correlacao": "corr-repetida-0001", "evento": "saga", "pedido": "a00e75aa", "estado": "ESTOQUE_RESERVADO"}
  {"correlacao": "corr-repetida-0001", "evento": "saga", "pedido": "a00e75aa", "estado": "PAGAMENTO_AUTORIZADO"}
  {"correlacao": "corr-repetida-0001", "evento": "saga", "pedido": "a00e75aa", "estado": "CONFIRMADA"}
  mensagens na fila de nota fiscal: 2
  {"correlacao": "corr-repetida-0001", "evento": "nota-fiscal: efeito executado", "pedido": "a00e75aa"}
  {"correlacao": "corr-repetida-0001", "evento": "nota-fiscal: duplicata ignorada", "pedido": "a00e75aa"}
  [OK] uma só nota fiscal

=== 7. Mensagem inválida vai para a DLQ ===
  {"correlacao": "-", "evento": "nota-fiscal: falha", "recebimento": "1", "erro": "'ocorridoEm' is a required property"}
  {"correlacao": "-", "evento": "nota-fiscal: falha", "recebimento": "2", "erro": "'ocorridoEm' is a required property"}
  {"correlacao": "-", "evento": "nota-fiscal: falha", "recebimento": "3", "erro": "'ocorridoEm' is a required property"}
  fila principal: 0 | DLQ: 1
  [OK] mensagem na DLQ

=== 8. Broker fora do ar: o evento fica na outbox ===
  {"correlacao": "corr-outbox-0001", "evento": "saga", "pedido": "bca2a582", "estado": "INICIADA"}
  {"correlacao": "corr-outbox-0001", "evento": "saga", "pedido": "bca2a582", "estado": "ESTOQUE_RESERVADO"}
  {"correlacao": "corr-outbox-0001", "evento": "saga", "pedido": "bca2a582", "estado": "PAGAMENTO_AUTORIZADO"}
  {"correlacao": "corr-outbox-0001", "evento": "saga", "pedido": "bca2a582", "estado": "CONFIRMADA"}
  [OK] nada publicado
  [OK] publicado quando o broker voltou

=== 9. Orquestrador cai depois de reservar o estoque e retoma ===
  {"correlacao": "corr-queda-0001", "evento": "saga", "pedido": "20a7a0fa", "estado": "INICIADA"}
  {"correlacao": "corr-queda-0001", "evento": "saga", "pedido": "20a7a0fa", "estado": "ESTOQUE_RESERVADO"}
  processo derrubado
  {"correlacao": "corr-queda-0001", "evento": "saga", "pedido": "20a7a0fa", "estado": "PAGAMENTO_AUTORIZADO"}
  {"correlacao": "corr-queda-0001", "evento": "saga", "pedido": "20a7a0fa", "estado": "CONFIRMADA"}
  [OK] SAGA retomada e confirmada
  [OK] estoque reservado uma única vez

=== 10. 20 compradores simultâneos para 5 unidades ===
  reservas=5 sem_estoque=15 saldo=0
  [OK] nenhuma venda além do saldo

=== 11. Transportadora fora do ar: a compra continua ===
  normal: (1790, 'transportadora')
  fora: (2490, 'contingencia') disjuntor=fechado
  fora: (2490, 'contingencia') disjuntor=aberto
  fora: (2490, 'contingencia') disjuntor=aberto
[código de saída: 0]
```
