"""Prova o CLI real em subprocessos com fixtures sintéticas, sem modelo ou rede."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def executar(suite: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "crivo_ia.cli", "avaliar", str(suite), "--formato", "json"],
        cwd=suite.parent,
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )


def gravar_suite(pasta: Path, nome: str, invariantes: dict[str, object]) -> Path:
    arquivo = pasta / f"{nome}.json"
    arquivo.write_text(
        json.dumps(
            {
                "suite": nome,
                "casos": [
                    {
                        "id": "fixture-sintetica",
                        "entrada": "texto inteiramente sintético",
                        "saida": "resultado sintético esperado",
                        "invariantes": invariantes,
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return arquivo


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="crivo-cli-") as temporario:
        pasta = Path(temporario)
        aprovada = executar(gravar_suite(pasta, "positiva", {"deve_conter": ["esperado"]}))
        if aprovada.returncode != 0:
            raise RuntimeError(f"CLI positiva: exit={aprovada.returncode}: {aprovada.stderr}")
        relatorio_ok = json.loads(aprovada.stdout)
        if not relatorio_ok["aprovado"] or relatorio_ok["aprovados"] != 1:
            raise RuntimeError("CLI positiva não aprovou exatamente o caso sintético.")

        reprovada = executar(gravar_suite(pasta, "regressao-injetada", {"proibido": ["resultado sintético"]}))
        if reprovada.returncode != 2:
            raise RuntimeError(f"CLI negativa: exit={reprovada.returncode}, esperado=2.")
        relatorio_falha = json.loads(reprovada.stdout)
        if relatorio_falha["aprovado"] or relatorio_falha["aprovados"] != 0:
            raise RuntimeError("CLI não captou a regressão sintética intencional.")
        if not any("Termo proibido presente" in falha for falha in relatorio_falha["resultados"][0]["falhas"]):
            raise RuntimeError("CLI reprovou sem registrar o motivo esperado.")

    print("CLI subprocess: 1 caso aprovado (exit 0), 1 regressão intencional captada (exit 2).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
