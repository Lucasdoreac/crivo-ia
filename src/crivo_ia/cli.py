"""Interface de linha de comando do crivo-ia."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .motor import avaliar_suite
from .relatorio import serializar_relatorio


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="crivo-ia", description="Avaliador determinístico e portão de regressão para IA.")
    sub = parser.add_subparsers(dest="comando", required=True)

    av = sub.add_parser("avaliar", help="Executa a suíte de avaliação.")
    av.add_argument("suite", type=Path, help="Arquivo JSON da suíte.")
    av.add_argument("--baseline", type=Path, help="Relatório JSON anterior para detectar regressão.")
    av.add_argument("--executar", action="store_true", help="Roda o comando da suíte e mede tempo e custo.")
    av.add_argument("--formato", choices=("texto", "markdown", "json"), default="texto")
    av.add_argument("--saida", type=Path, help="Arquivo de saída opcional.")

    args = parser.parse_args(argv)
    try:
        rel = avaliar_suite(args.suite, baseline_caminho=args.baseline, executar=args.executar)
    except (ValueError, KeyError, OSError) as exc:
        print(f"Suíte inválida: {exc}", file=sys.stderr)
        return 1
    texto = serializar_relatorio(rel, args.formato)

    if args.saida:
        args.saida.write_text(texto, encoding="utf-8")
    else:
        print(texto)

    return 0 if rel.aprovado else 2


if __name__ == "__main__":
    sys.exit(main())
