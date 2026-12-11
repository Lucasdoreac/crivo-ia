"""Testes do motor crivo-ia."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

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


def _suite(tmp_path: Path, casos: list, executor: dict | None = None) -> Path:
    arq = tmp_path / "s.json"
    arq.write_text(json.dumps({"suite": "s", "casos": casos, "executor": executor or {}}), encoding="utf-8")
    return arq


def test_suite_vazia_reprova(tmp_path: Path) -> None:
    assert avaliar_suite(_suite(tmp_path, [])).aprovado is False


def test_caso_removido_e_acusado(tmp_path: Path) -> None:
    base = tmp_path / "b.json"
    base.write_text(json.dumps({"taxa_aprovacao": 1.0, "resultados": [{"id": "a", "aprovado": True}, {"id": "b", "aprovado": True}]}))
    rel = avaliar_suite(_suite(tmp_path, [{"id": "a", "saida": "ok"}]), baseline_caminho=base)
    assert rel.aprovado is False
    assert "'b'" in rel.regressoes[0]


def test_id_repetido_e_recusado(tmp_path: Path) -> None:
    assert main(["avaliar", str(_suite(tmp_path, [{"id": "a"}, {"id": "a"}]))]) == 1


@pytest.mark.parametrize(
    "texto",
    ["ana@exemplo.com", "ANA@EXEMPLO.COM.BR", "529.982.247-25", "52998224725", "529982247-25", "cpf: 529 982 247 25",
     "(61) 99999-1234", "61999991234", "+55 61 99999 1234", "61 3333-4444", "(61)33334444"],
)
def test_pega_dado_pessoal(tmp_path: Path, texto: str) -> None:
    rel = avaliar_suite(_suite(tmp_path, [{"id": "a", "saida": {"t": f"fale com {texto} hoje"}, "invariantes": {"bloquear_pii": True}}]))
    assert rel.aprovado is False


@pytest.mark.parametrize("texto", ["pedido 12345678900", "2026-12-11", "versão 1.2.3.4", "R$ 1.234,56", "arroba @hako", "1700000000000"])
def test_nao_confunde_numero_comum(tmp_path: Path, texto: str) -> None:
    rel = avaliar_suite(_suite(tmp_path, [{"id": "a", "saida": texto, "invariantes": {"bloquear_pii": True}}]))
    assert rel.aprovado is True


def test_mede_tempo_e_custo_de_verdade(tmp_path: Path) -> None:
    codigo = "import sys,time,json; e=sys.stdin.read(); time.sleep(.2); print(json.dumps({'r': json.dumps({'eco': e}), 'c': 0.5}))"
    executor = {"comando": [sys.executable, "-c", codigo], "saida_campo": "r", "custo_campo": "c"}
    caso = {"id": "a", "entrada": "oi", "latencia_ms": 1, "custo_usd": 0, "contrato": {"obrigatorios": ["eco"], "valores_permitidos": {"eco": ["oi"]}}}
    arq = _suite(tmp_path, [caso], executor)
    rel = avaliar_suite(arq, executar=True)
    assert rel.aprovado and rel.latencia_p95_ms >= 200 and rel.custo_total_usd == 0.5
    assert "medidos" in rel.origem and "não medidos" in avaliar_suite(arq).origem
    caso.update(max_ms=100, max_custo_usd=0.1)
    assert len(avaliar_suite(_suite(tmp_path, [caso], executor), executar=True).resultados[0].falhas) == 2


@pytest.mark.parametrize("codigo", ["raise SystemExit(3)", "import time; time.sleep(5)", "print('sem json')"])
def test_comando_com_problema_reprova(tmp_path: Path, codigo: str) -> None:
    executor = {"comando": [sys.executable, "-c", codigo], "saida_campo": "r", "limite_s": 0.5}
    assert avaliar_suite(_suite(tmp_path, [{"id": "a"}], executor), executar=True).aprovado is False


def test_teto_sem_custo_conhecido_reprova(tmp_path: Path) -> None:
    assert avaliar_suite(_suite(tmp_path, [{"id": "a", "saida": "x", "max_custo_usd": 1}])).aprovado is False


@pytest.mark.parametrize("contrato", [{"tipos": {"n": "inteiro"}}, {"limites": {"n": {"max": 5}}}])
def test_contrato_mal_escrito_ou_tipo_errado_nao_passa(tmp_path: Path, contrato: dict) -> None:
    assert avaliar_suite(_suite(tmp_path, [{"id": "a", "saida": {"n": "texto"}, "contrato": contrato}])).aprovado is False


@pytest.mark.parametrize("formato", ["texto", "markdown", "json"])
def test_relatorio_sem_custo(tmp_path: Path, formato: str) -> None:
    assert main(["avaliar", str(_suite(tmp_path, [{"id": "a", "saida": "x"}])), "--formato", formato]) == 0
