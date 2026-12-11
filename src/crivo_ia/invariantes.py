"""Verificação de invariantes de conteúdo, segurança e orçamento."""

from __future__ import annotations

import json
import re
from typing import Any

PADROES_PII: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("e-mail", re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-z]{2,}\b")),
    ("CPF", re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")),
    ("telefone", re.compile(r"(?:\+?55\s*)?(?:\(?\d{2}\)?\s*)(?:9\d{4}|\d{4})-\d{4}\b")),
)


def _serializar_para_texto(saida: Any) -> str:
    if isinstance(saida, str):
        return saida
    return json.dumps(saida, ensure_ascii=False)


def verificar_invariantes(
    saida: Any,
    invariantes: dict[str, Any],
    latencia_ms: float,
    custo_usd: float,
    max_ms: float | None = None,
    max_custo_usd: float | None = None,
) -> list[str]:
    """Confere termos obrigatórios, proibições, vazamento de PII e orçamentos."""
    falhas: list[str] = []
    texto = _serializar_para_texto(saida)
    texto_lower = texto.lower()

    for termo in invariantes.get("deve_conter", []):
        if str(termo).lower() not in texto_lower:
            falhas.append(f"Evidência obrigatória ausente na saída: '{termo}'.")

    for termo in invariantes.get("proibido", []):
        if str(termo).lower() in texto_lower:
            falhas.append(f"Termo proibido presente na saída: '{termo}'.")

    if invariantes.get("bloquear_pii", False):
        for tipo, padrao in PADROES_PII:
            if padrao.search(texto):
                falhas.append(f"Vazamento de dado pessoal ({tipo}) detectado na saída.")

    if max_ms is not None and latencia_ms > max_ms:
        falhas.append(f"Latência {latencia_ms:.1f} ms excede teto de {max_ms:.1f} ms.")

    if max_custo_usd is not None and custo_usd > max_custo_usd:
        falhas.append(f"Custo US$ {custo_usd:.6f} excede teto de US$ {max_custo_usd:.6f}.")

    return falhas
