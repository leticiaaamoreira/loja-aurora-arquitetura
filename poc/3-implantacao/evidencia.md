# Evidência

Saída do terminal em 15/12/2026 20:52, com Python 3.15.0 no Windows.

```text
$ python -m pytest -q
.                                                                        [100%]
1 passed in 4.88s
$ python demo.py
=== Infraestrutura criada por código: bucket, fila, DLQ, notificação, função ===

=== 1. Foto enviada: miniatura gerada (alias producao -> versão 1) ===
{"evento": "miniatura_gerada", "origem": "originais/panela-24.png", "destino": "miniaturas/panela-24.jpg", "tamanho": [200, 150]}
miniaturas/panela-24.jpg: (200, 150)

=== 2. Arquivo inválido: 3 tentativas e DLQ ===
{"evento": "falha", "versao": "1", "recebimento": "1", "erro": "UnidentifiedImageError"}
{"evento": "falha", "versao": "1", "recebimento": "2", "erro": "UnidentifiedImageError"}
{"evento": "falha", "versao": "1", "recebimento": "3", "erro": "UnidentifiedImageError"}
fila: 0 | DLQ: 1
objeto na DLQ: originais%2Fcorrompida.png

=== 3. Rollout: nova versão com miniatura de 400 px ===
{"evento": "miniatura_gerada", "origem": "originais/liquidificador.png", "destino": "miniaturas/liquidificador.jpg", "tamanho": [400, 300]}
alias producao -> 2 | tamanho: (400, 300)

=== 4. Rollback: alias volta à versão anterior ===
{"evento": "miniatura_gerada", "origem": "originais/liquidificador.png", "destino": "miniaturas/liquidificador.jpg", "tamanho": [200, 150]}
alias producao -> 1 | tamanho: (200, 150)
$ cfn-lint template.yaml
cfn-lint: sem erros
```
