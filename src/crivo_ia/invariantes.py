"""Verificação de invariantes de conteúdo, segurança e orçamento."""

from __future__ import annotations

import json
import re
from typing import Any

PADROES_PII: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("e-mail", re.compile(r"[a-z0-9._%+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}", re.I)),
    ("CPF", re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}[-/ ]?\d{2}(?!\d)|\bcpf\D{0,12}\d{3}[. -]?\d{3}[. -]?\d{3}[. -]?\d{2}(?!\d)", re.I)),
    ("telefone", re.compile(r"(?<!\d)(?:\+?55[\s-]*)?(?:\([1-9]{2}\)|[1-9]{2})[\s.-]*9\d{4}[\s.-]?\d{4}(?!\d)")),
    ("telefone", re.compile(r"(?<!\d)(?:\+?55[\s-]*)?(?:\([1-9]{2}\)[\s.-]*[2-5]\d{3}[\s.-]?\d{4}|[1-9]{2}[\s.]+[2-5]\d{3}-\d{4})(?!\d)")),
)
ONZE_DIGITOS = re.compile(r"(?<![\d.-])(\d{9})-?(\d{2})(?![\d.-])")


def cpf_valido(numero: str) -> bool:
    """Confere os dois dígitos finais do CPF."""
    d = [int(c) for c in numero]
    if len(d) != 11 or len(set(d)) == 1:
        return False
    for n in (9, 10):
        if sum(d[i] * (n + 1 - i) for i in range(n)) * 10 % 11 % 10 != d[n]:
            return False
    return True


def achar_pii(texto: str) -> list[str]:
    """Lista os tipos de dado pessoal presentes no texto."""
    tipos = {tipo for tipo, padrao in PADROES_PII if padrao.search(texto)}
    if any(cpf_valido(a + b) for a, b in ONZE_DIGITOS.findall(texto)):
        tipos.add("CPF")
    return sorted(tipos)


def _serializar_para_texto(saida: Any) -> str:
    if isinstance(saida, str):
        return saida
    return json.dumps(saida, ensure_ascii=False)


def verificar_invariantes(
    saida: Any,
    invariantes: dict[str, Any],
    latencia_ms: float,
    custo_usd: float | None,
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
        for tipo in achar_pii(texto):
            falhas.append(f"Vazamento de dado pessoal ({tipo}) detectado na saída.")

    if max_ms is not None and latencia_ms > max_ms:
        falhas.append(f"Latência {latencia_ms:.1f} ms excede teto de {max_ms:.1f} ms.")

    if max_custo_usd is not None and custo_usd is None:
        falhas.append("O caso tem teto de custo, mas o custo não é conhecido.")
    elif max_custo_usd is not None and custo_usd > max_custo_usd:
        falhas.append(f"Custo US$ {custo_usd:.6f} excede teto de US$ {max_custo_usd:.6f}.")

    return falhas
