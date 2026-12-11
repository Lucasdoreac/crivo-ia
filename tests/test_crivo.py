"""Testes do motor crivo-ia."""

from __future__ import annotations

import json
from pathlib import Path

from crivo_ia.cli import main
from crivo_ia.motor import avaliar_suite


def test_aprova_suite_valida_com_metricas(tmp_path: Path) -> None:
    suite = tmp_path / "ok.json"
    suite.write_text(
        json.dumps(
            {
                "suite": "demo",
                "casos": [
                    {
                        "id": "c1",
                        "saida": {"acao": "escalar", "confianca": 0.9},
                        "latencia_ms": 100,
                        "custo_usd": 0.001,
                        "contrato": {
                            "obrigatorios": ["acao", "confianca"],
                            "tipos": {"acao": "str", "confianca": "float"},
                            "limites": {"confianca": {"min": 0.0, "max": 1.0}},
                        },
                        "invariantes": {"bloquear_pii": True},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    rel = avaliar_suite(suite)
    assert rel.aprovado is True
    assert rel.taxa_aprovacao == 1.0
    assert rel.latencia_p95_ms == 100.0


def test_bloqueia_contrato_invalido_pii_e_orcamento(tmp_path: Path) -> None:
    suite = tmp_path / "falha.json"
    suite.write_text(
        json.dumps(
            {
                "suite": "falhas",
                "casos": [
                    {
                        "id": "c-ruim",
                        "saida": {"acao": "enviar", "contato": "teste@exemplo.com"},
                        "latencia_ms": 950,
                        "custo_usd": 0.05,
                        "max_ms": 300,
                        "max_custo_usd": 0.01,
                        "contrato": {
                            "obrigatorios": ["acao", "fonte"],
                            "valores_permitidos": {"acao": ["escalar"]},
                        },
                        "invariantes": {"deve_conter": ["fonte"], "bloquear_pii": True},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    rel = avaliar_suite(suite)
    assert rel.aprovado is False
    texto = " ".join(rel.resultados[0].falhas)
    assert "fonte" in texto
    assert "Vazamento de dado pessoal" in texto
    assert "Latência" in texto
    assert "Custo" in texto


def test_detecta_regressao_contra_baseline_e_cli_retorna_2(tmp_path: Path) -> None:
    base = tmp_path / "baseline.json"
    base.write_text(
        json.dumps({"taxa_aprovacao": 1.0, "resultados": [{"id": "c1", "aprovado": True}]}),
        encoding="utf-8",
    )

    suite = tmp_path / "atual.json"
    suite.write_text(
        json.dumps(
            {
                "suite": "regressao",
                "casos": [
                    {
                        "id": "c1",
                        "saida": "faltou a chave obrigatória",
                        "latencia_ms": 80,
                        "custo_usd": 0.001,
                        "contrato": {"obrigatorios": ["categoria"]},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    rel = avaliar_suite(suite, baseline_caminho=base)
    assert rel.aprovado is False
    assert any("Regressão no caso 'c1'" in r for r in rel.regressoes)
    assert main(["avaliar", str(suite), "--baseline", str(base), "--formato", "markdown"]) == 2
