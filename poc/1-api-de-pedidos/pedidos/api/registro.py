"""Log estruturado, uma linha JSON por evento, sempre com a correlação."""
import json
import sys
from datetime import datetime, timezone


def registrar(servico: str, correlacao: str, evento: str, **campos) -> None:
    linha = {"hora": datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3], "servico": servico,
             "correlacao": correlacao, "evento": evento, **campos}
    print(json.dumps(linha, ensure_ascii=False), file=sys.stdout, flush=True)


def problema(status: int, codigo: str, titulo: str, correlacao: str, detalhe: str = "", cabecalhos=None):
    from fastapi.responses import JSONResponse

    corpo = {"type": f"https://loja-aurora.example/erros/{codigo}", "title": titulo, "status": status,
             "codigo": codigo, "correlacaoId": correlacao}
    if detalhe:
        corpo["detail"] = detalhe
    return JSONResponse(corpo, status_code=status, media_type="application/problem+json",
                        headers={"X-Correlation-Id": correlacao, **(cabecalhos or {})})
