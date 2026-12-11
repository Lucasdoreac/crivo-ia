"""Faz o papel da IA no exemplo: responde sempre igual, sem rede nem custo."""

import json
import sys

sys.stdin.read()
print(json.dumps({"resposta": json.dumps({"categoria": "tecnica"}), "custo": 0}))
