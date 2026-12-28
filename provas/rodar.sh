#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
uv sync --locked --python 3.12
uv run --locked --python 3.12 pytest -q
for prova in provas/*.py; do
    case "$prova" in
        */harness2_local.py)
            if [ -z "${HARNESS2_SRC:-}" ]; then
                printf '%s\n' 'Harness²: INCONCLUSIVE (defina HARNESS2_SRC para um checkout do pin registrado).'
                continue
            fi
            HARNESS2_SRC="$(cd "$HARNESS2_SRC" && pwd)"
            export HARNESS2_SRC
            PYTHONPATH="$HARNESS2_SRC:src${PYTHONPATH:+:$PYTHONPATH}" uv run --locked --python 3.12 python "$prova" ;;
        *) uv run --locked --python 3.12 python "$prova" ;;
    esac
done
