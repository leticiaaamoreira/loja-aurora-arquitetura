import json


def registrar(correlacao: str, evento: str, **campos) -> None:
    print("  " + json.dumps({"correlacao": correlacao, "evento": evento, **campos}, ensure_ascii=False))
