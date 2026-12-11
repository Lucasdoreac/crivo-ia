"""Roda o comando de IA de verdade e mede tempo e custo."""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import replace
from typing import Any

from .modelos import CasoAvaliacao


def _campo(dados: Any, caminho: str) -> Any:
    for parte in caminho.split("."):
        if not isinstance(dados, dict) or parte not in dados:
            raise KeyError(caminho)
        dados = dados[parte]
    return dados


def coletar(caso: CasoAvaliacao, executor: dict[str, Any]) -> CasoAvaliacao:
    """Envia a entrada do caso ao comando; o tempo é medido aqui e o custo vem da resposta."""
    comando = executor.get("comando")
    if not isinstance(comando, list) or not comando or not all(isinstance(c, str) for c in comando):
        raise ValueError("O executor precisa de 'comando' em lista de textos.")
    limite = float(executor.get("limite_s", 120))
    inicio = time.perf_counter()
    try:
        r = subprocess.run(comando, input=caso.entrada, capture_output=True, text=True, timeout=limite)
    except subprocess.TimeoutExpired:
        return replace(caso, saida=None, latencia_ms=limite * 1000, custo_usd=None, medido=True, erro=f"Passou do limite de {limite:g} s.")
    except OSError:
        return replace(caso, saida=None, latencia_ms=0.0, custo_usd=None, medido=True, erro=f"Não foi possível iniciar '{comando[0]}'.")
    latencia = (time.perf_counter() - inicio) * 1000
    base = replace(caso, saida=None, latencia_ms=latencia, custo_usd=None, medido=True)
    if r.returncode:
        return replace(base, erro=f"O comando saiu com código {r.returncode}.")

    saida: Any = r.stdout.strip()
    custo = None
    try:
        if executor.get("saida_campo") or executor.get("custo_campo"):
            envelope = json.loads(saida)
            if executor.get("custo_campo"):
                custo = float(_campo(envelope, executor["custo_campo"]))
            saida = _campo(envelope, executor["saida_campo"]) if executor.get("saida_campo") else envelope
    except (ValueError, KeyError, TypeError):
        return replace(base, erro="A resposta do comando não tem os campos esperados.")
    if caso.contrato and isinstance(saida, str):
        try:
            saida = json.loads(saida)
        except ValueError:
            pass  # o contrato acusa que não é objeto JSON
    return replace(base, saida=saida, custo_usd=custo)
