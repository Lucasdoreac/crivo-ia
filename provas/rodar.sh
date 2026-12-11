#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export UV_OFFLINE=1 UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1
uv run --offline --with pytest pytest -q
for prova in provas/*.py; do
    case "$prova" in
        */harness2_local.py)
            PYTHONPATH="src:${HARNESS2_SRC:-/private/tmp/harness2-crivo-ia}" python3.12 "$prova" ;;
        *) python3 "$prova" ;;
    esac
done
