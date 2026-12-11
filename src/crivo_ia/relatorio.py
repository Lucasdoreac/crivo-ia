"""Formatadores de relatório do crivo-ia."""

from __future__ import annotations

import json

from .modelos import RelatorioAvaliacao


def _custo(valor: float | None) -> str:
    return "custo não informado" if valor is None else f"US$ {valor:.5f}"


def formatar_texto(rel: RelatorioAvaliacao) -> str:
    estado = "APROVADO" if rel.aprovado else "BLOQUEADO"
    linhas = [
        f"Suíte: {rel.suite} [{estado}]",
        f"Aprovação: {rel.taxa_aprovacao:.1%} | Latência P50/P95: {rel.latencia_p50_ms:.1f}/{rel.latencia_p95_ms:.1f} ms | Custo: US$ {rel.custo_total_usd:.6f}",
        f"Tempo e custo {rel.origem}.",
    ]
    for reg in rel.regressoes:
        linhas.append(f"! REGRESSÃO: {reg}")
    for r in rel.resultados:
        marca = "OK" if r.aprovado else "FALHA"
        detalhe = "" if r.aprovado else " -> " + "; ".join(r.falhas)
        linhas.append(f"- [{marca}] {r.id} ({r.latencia_ms:.1f} ms, {_custo(r.custo_usd)}){detalhe}")
    return "\n".join(linhas)


def formatar_markdown(rel: RelatorioAvaliacao) -> str:
    estado = "Aprovado" if rel.aprovado else "Bloqueado"
    linhas = [
        f"## Avaliação `{rel.suite}` · {estado}",
        "",
        "| Métrica | Valor |",
        "|---|---|",
        f"| Taxa de aprovação | {rel.taxa_aprovacao:.1%} |",
        f"| Latência P50 / P95 | {rel.latencia_p50_ms:.1f} ms / {rel.latencia_p95_ms:.1f} ms |",
        f"| Tempo e custo | {rel.origem} |",
        f"| Custo acumulado | US$ {rel.custo_total_usd:.6f} |",
        "",
        "| Caso | Estado | Latência | Detalhes |",
        "|---|---|---|---|",
    ]
    for r in rel.resultados:
        det = "Conforme" if r.aprovado else "; ".join(r.falhas)
        linhas.append(f"| `{r.id}` | {'OK' if r.aprovado else 'Falha'} | {r.latencia_ms:.1f} ms | {det} |")
    if rel.regressoes:
        linhas.extend(["", "### Regressões detectadas"])
        linhas.extend(f"- {reg}" for reg in rel.regressoes)
    return "\n".join(linhas)


def serializar_relatorio(rel: RelatorioAvaliacao, formato: str) -> str:
    if formato == "texto":
        return formatar_texto(rel)
    if formato == "markdown":
        return formatar_markdown(rel)
    if formato == "json":
        return json.dumps(rel.para_dict(), ensure_ascii=False, indent=2)
    raise ValueError(f"Formato desconhecido: {formato}")
