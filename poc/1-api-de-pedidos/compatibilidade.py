"""Falha quando uma nova versão do contrato quebra clientes da anterior.

Uso: python compatibilidade.py contrato-antigo.yaml contrato-novo.yaml
"""
import sys

import yaml


def quebras(antigo: dict, novo: dict) -> list[str]:
    erros = []
    for rota, operacoes in antigo["paths"].items():
        for metodo, operacao in operacoes.items():
            atual = novo["paths"].get(rota, {}).get(metodo)
            if atual is None:
                erros.append(f"operação removida: {metodo.upper()} {rota}")
                continue
            for status in operacao["responses"]:
                if status not in atual["responses"]:
                    erros.append(f"resposta removida: {metodo.upper()} {rota} {status}")
    for nome, esquema in antigo["components"]["schemas"].items():
        atual = novo["components"]["schemas"].get(nome)
        if atual is None:
            erros.append(f"esquema removido: {nome}")
            continue
        for campo, definicao in esquema.get("properties", {}).items():
            if campo not in atual.get("properties", {}):
                erros.append(f"campo removido ou renomeado: {nome}.{campo}")
            elif definicao.get("type") != atual["properties"][campo].get("type"):
                erros.append(f"tipo alterado: {nome}.{campo}")
        entrada = nome.endswith("Entrada")
        antes, depois = set(esquema.get("required", [])), set(atual.get("required", []))
        for campo in sorted(depois - antes if entrada else antes - depois):
            erros.append(f"{'novo campo obrigatório' if entrada else 'campo deixou de ser garantido'}: {nome}.{campo}")
    return erros


if __name__ == "__main__":
    a, b = (yaml.safe_load(open(f, encoding="utf-8")) for f in sys.argv[1:3])
    problemas = quebras(a, b)
    print("\n".join(problemas) or "compatível")
    sys.exit(1 if problemas else 0)
