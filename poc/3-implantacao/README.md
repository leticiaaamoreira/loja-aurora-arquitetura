# POC 3 · Implantação (opção B: função acionada por evento)

Uma foto de produto enviada ao S3 gera uma notificação na fila, e a função cria a miniatura. S3, SQS, IAM e Lambda são simulados pelo Moto.

## Executar

Pré-requisito: Python 3.12 ou mais novo. Não precisa de Docker nem de conta na nuvem.

```bash
cd poc/3-implantacao
python -m venv .venv
source .venv/bin/activate        # Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
python -m pytest -q
python demo.py
cfn-lint template.yaml && echo "cfn-lint: sem erros"
```

## Como a simulação funciona

O Moto cria a função, as versões e o alias, mas só executa código de Lambda dentro de um contêiner com a imagem da AWS. Para rodar sem Docker, `executor.py` faz o papel do mapeamento SQS → Lambda e chama o handler no próprio processo, com a configuração da versão apontada pelo alias `producao`.

Consequência: rollout e rollback demonstrados trocam a **configuração** da versão (lado da miniatura). O código é o mesmo nas duas. Empacotamento, permissões e partida a frio não são testados.

## Arquivos

| Arquivo | Papel |
|---|---|
| `funcao/handler.py` | Função |
| `infra.py` | Infraestrutura por código, sobre o Moto |
| `template.yaml` | Equivalente em AWS SAM, validado e **não implantado** |

## Origem

Código escrito para este trabalho; nenhum trecho das ODAs foi copiado.

[Evidência](evidencia.md)
