"""Validação determinística de contratos estruturados para saídas de IA."""

from __future__ import annotations

import math
from typing import Any

MAPA_TIPOS: dict[str, type | tuple[type, ...]] = {
    "str": str,
    "int": int,
    "float": (int, float),
    "bool": bool,
    "list": list,
    "dict": dict,
}


def validar_contrato(saida: Any, contrato: dict[str, Any]) -> list[str]:
    """Verifica campos obrigatórios, tipos, enumerações e limites numéricos."""
    if not contrato:
        return []

    falhas: list[str] = []
    if not isinstance(saida, dict):
        return [f"Contrato exige objeto JSON (dict), mas recebeu {type(saida).__name__}."]

    obrigatorios = contrato.get("obrigatorios", [])
    for campo in obrigatorios:
        if campo not in saida or saida[campo] is None:
            falhas.append(f"Campo obrigatório ausente ou nulo: '{campo}'.")

    tipos = contrato.get("tipos", {})
    for campo, esperado in tipos.items():
        if campo not in saida or saida[campo] is None:
            continue
        py_tipo = MAPA_TIPOS.get(str(esperado))
        if py_tipo is None:
            falhas.append(f"O contrato pede um tipo desconhecido em '{campo}': {esperado}.")
            continue
        valor = saida[campo]
        if esperado in {"int", "float"} and isinstance(valor, bool):
            falhas.append(f"Campo '{campo}' deve ser {esperado}, não bool.")
        elif not isinstance(valor, py_tipo):
            falhas.append(f"Campo '{campo}' esperado como {esperado}, recebido {type(valor).__name__}.")

    enum = contrato.get("valores_permitidos", {})
    for campo, permitidos in enum.items():
        if campo in saida and saida[campo] not in permitidos:
            falhas.append(f"Campo '{campo}' com valor '{saida[campo]}' fora de {permitidos}.")

    limites = contrato.get("limites", {})
    for campo, regra in limites.items():
        if campo not in saida or saida[campo] is None:
            continue
        if isinstance(saida[campo], bool) or not isinstance(saida[campo], (int, float)) or not math.isfinite(saida[campo]):
            falhas.append(f"Campo '{campo}' tem limite e precisa ser um número finito.")
            continue
        val = float(saida[campo])
        if "min" in regra and val < float(regra["min"]):
            falhas.append(f"Campo '{campo}' ({val}) abaixo do mínimo ({regra['min']}).")
        if "max" in regra and val > float(regra["max"]):
            falhas.append(f"Campo '{campo}' ({val}) acima do máximo ({regra['max']}).")

    return falhas
