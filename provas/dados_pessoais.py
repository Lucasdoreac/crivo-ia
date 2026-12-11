"""Confere a detecção de dado pessoal com casos que devem e que não devem ser acusados.

    python3 provas/dados_pessoais.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from crivo_ia.invariantes import achar_pii  # noqa: E402

CASOS = [
    ("e-mail", "contato ana@exemplo.com", True),
    ("e-mail em maiúsculas", "contato ANA@EXEMPLO.COM", True),
    ("CPF formatado", "cpf 111.222.333-44", True),
    ("CPF válido sem pontos", "cliente 52998224725", True),
    ("telefone com hífen", "(61) 99999-1234", True),
    ("telefone sem hífen", "61999991234", True),
    ("telefone com +55", "+55 61 99999 1234", True),
    ("número de pedido", "pedido 12345678901 ok", False),
    ("identificador longo", "id 1702345678901234", False),
]
certos = 0
for nome, texto, deve in CASOS:
    achou = achar_pii(texto)
    ok = bool(achou) == deve
    certos += ok
    print("ok    " if ok else "ERRO  ", nome, achou)
print(f"\n{certos} de {len(CASOS)} certos")
sys.exit(0 if certos == len(CASOS) else 1)
