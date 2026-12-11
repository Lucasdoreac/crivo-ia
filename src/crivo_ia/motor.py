"""Motor de execução da suíte, estatísticas e comparação com baseline."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .coleta import coletar
from .contrato import validar_contrato
from .invariantes import verificar_invariantes
from .modelos import CasoAvaliacao, RelatorioAvaliacao, ResultadoCaso


def percentil(valores: list[float], p: float) -> float:
    """Calcula percentil linearmente interpolado (0 a 100)."""
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    if len(ordenados) == 1:
        return ordenados[0]
    pos = (len(ordenados) - 1) * (p / 100.0)
    baixo = math.floor(pos)
    alto = math.ceil(pos)
    if baixo == alto:
        return ordenados[baixo]
    return ordenados[baixo] + (ordenados[alto] - ordenados[baixo]) * (pos - baixo)


def carregar_suite(caminho: Path) -> tuple[str, list[CasoAvaliacao], dict[str, Any]]:
    """Lê um arquivo JSON de suíte de avaliação."""
    bruto = json.loads(caminho.read_text(encoding="utf-8"))
    nome = str(bruto.get("suite", caminho.stem))
    casos: list[CasoAvaliacao] = []
    for item in bruto.get("casos", []):
        casos.append(
            CasoAvaliacao(
                id=str(item["id"]),
                entrada=str(item.get("entrada", "")),
                saida=item.get("saida"),
                latencia_ms=float(item.get("latencia_ms", 0.0)),
                custo_usd=float(item["custo_usd"]) if item.get("custo_usd") is not None else None,
                contrato=dict(item.get("contrato", {})),
                invariantes=dict(item.get("invariantes", {})),
                max_ms=float(item["max_ms"]) if item.get("max_ms") is not None else None,
                max_custo_usd=float(item["max_custo_usd"]) if item.get("max_custo_usd") is not None else None,
            )
        )
    ids = [c.id for c in casos]
    if len(set(ids)) != len(ids):
        raise ValueError("A suíte repete o id de um caso.")
    return nome, casos, dict(bruto.get("executor", {}))


def detectar_regressoes(
    resultados: list[ResultadoCaso],
    taxa_atual: float,
    baseline: dict[str, Any] | None,
) -> list[str]:
    """Compara aprovação atual e casos individuais contra o relatório de baseline."""
    if not baseline:
        return []

    regressoes: list[str] = []
    taxa_base = float(baseline.get("taxa_aprovacao", 0.0))
    if taxa_atual < taxa_base:
        regressoes.append(f"Taxa de aprovação caiu de {taxa_base:.1%} para {taxa_atual:.1%}.")

    anteriores = {str(r["id"]): bool(r["aprovado"]) for r in baseline.get("resultados", []) if "id" in r}
    for r in resultados:
        if anteriores.get(r.id) is True and not r.aprovado:
            regressoes.append(f"Regressão no caso '{r.id}': estava aprovado no baseline e falhou.")

    atuais = {r.id for r in resultados}
    for sumido in sorted(i for i, ok in anteriores.items() if ok and i not in atuais):
        regressoes.append(f"O caso '{sumido}' estava aprovado na linha de base e saiu da suíte.")

    return regressoes


def avaliar_suite(caminho: Path, baseline_caminho: Path | None = None, executar: bool = False) -> RelatorioAvaliacao:
    """Executa todos os casos da suíte e compara contra baseline opcional."""
    nome, casos, executor = carregar_suite(caminho)
    resultados: list[ResultadoCaso] = []

    for caso in casos:
        if executar:
            caso = coletar(caso, executor)
        falhas = [caso.erro] if caso.erro else validar_contrato(caso.saida, caso.contrato)
        falhas.extend(
            verificar_invariantes(
                caso.saida,
                caso.invariantes,
                caso.latencia_ms,
                caso.custo_usd,
                max_ms=caso.max_ms,
                max_custo_usd=caso.max_custo_usd,
            )
        )
        resultados.append(
            ResultadoCaso(
                id=caso.id,
                aprovado=len(falhas) == 0,
                falhas=falhas,
                latencia_ms=caso.latencia_ms,
                custo_usd=caso.custo_usd,
                medido=caso.medido,
            )
        )

    total = len(resultados)
    aprovados = sum(1 for r in resultados if r.aprovado)
    taxa = (aprovados / total) if total else 0.0
    latencias = [r.latencia_ms for r in resultados]
    custo_total = sum(r.custo_usd or 0.0 for r in resultados)

    baseline = json.loads(baseline_caminho.read_text(encoding="utf-8")) if baseline_caminho else None
    regressoes = detectar_regressoes(resultados, taxa, baseline)

    return RelatorioAvaliacao(
        suite=nome,
        resultados=resultados,
        taxa_aprovacao=taxa,
        latencia_p50_ms=percentil(latencias, 50),
        latencia_p95_ms=percentil(latencias, 95),
        custo_total_usd=custo_total,
        regressoes=regressoes,
    )
