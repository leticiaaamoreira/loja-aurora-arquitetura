# ADR-006 · Contêineres gerenciados para serviços e função para tarefas esporádicas

- **Estado:** aceita
- **Data:** 2026-12-15
- **Parte:** [7 · Nuvem e implantação](../docs/7-nuvem-e-implantacao.md)

## Contexto

Serviços que atendem o tempo todo, picos sazonais, tarefas esporádicas (miniaturas) e nenhum time de infraestrutura.

## Forças

Operação · latência previsível · elasticidade · custo · lock-in.

## Alternativas

| Alternativa | Operação | Latência | Elasticidade | Custo em repouso | Lock-in |
|---|---|---|---|---|---|
| Máquinas virtuais | Alta | Previsível | Lenta | Pago | Baixo |
| Kubernetes gerenciado (EKS) | Alta | Previsível | Boa | Pago, mais o plano de controle | Baixo |
| **ECS Fargate + Lambda pontual** | Baixa | Previsível | Boa | Mínimo de tarefas | Médio |
| Tudo em funções | Baixa | Partida a frio | Muito boa | Próximo de zero | Alto |

## Decisão

ECS Fargate para os serviços, Lambda para miniaturas, dados e filas gerenciados, uma região (`sa-east-1`) com múltiplas zonas, infraestrutura como código.

## Caso real: iFood (contra copiar o Kubernetes)

O iFood usa Amazon EKS e relata processar até 60 milhões de requisições por minuto, com redução de custo ([AWS](https://aws.amazon.com/solutions/case-studies/innovators/ifood/)). Em outro contexto, a área financeira dividiu um monólito em três serviços orientados a eventos e relata menor tempo de recuperação ([blog AWS](https://aws.amazon.com/pt/blogs/aws-brasil/como-ifood-se-beneficiou-da-arquitetura-orientada-a-eventos-para-modernizar-seu-midware-financeiro/)).

**O que aproveitamos:** serviços gerenciados, eventos e divisão pequena. **O que não copiamos:** Kubernetes; a escala e a capacidade de plataforma do iFood não são as da Loja. São relatos do fornecedor de nuvem, não avaliação independente.

## Consequências

- (+) Sem nós nem cluster para atualizar.
- (−) Lock-in moderado na definição de implantação.
- (−) Há custo mínimo mesmo sem tráfego.

Evidência: a [POC 3](../poc/3-implantacao/evidencia.md) cobre só o caminho da função; o caminho em contêiner **não** foi executado.

## Gatilho de revisão

Revisar se houver um time de plataforma, mais de 15 serviços, necessidade de rodar em outro provedor ou computação acima de 30% do custo mensal com uso baixo.
