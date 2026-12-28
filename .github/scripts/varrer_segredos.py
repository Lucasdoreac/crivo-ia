"""Varredura de segredos com prova de cobertura: a árvore exata do SHA e o histórico alcançável.

    python3 .github/scripts/varrer_segredos.py /caminho/do/gitleaks SHA

Falha se a entrada for inválida, se nada for varrido (zero arquivos, bytes ou commits) ou se o
scanner não passar nos controles: acusar um token sintético gerado na hora e aprovar um texto limpo.
A árvore vem dos blobs do git, sem arquivos não rastreados. A saída só tem contagens, caminhos e
regras; a saída do scanner nunca é repassada.
"""
import json
import os
import re
import secrets
import string
import subprocess
import sys
import tempfile
from pathlib import Path

ACHOU = 2
PROIBIDOS = (".gitleaks.toml", ".gitleaksignore")
ANSI = re.compile(r"\x1b\[[0-9;]*m")


class Falha(Exception):
    pass


def git(repo, *args, entrada=None):
    r = subprocess.run(["git", "-C", str(repo), *args], input=entrada, capture_output=True, timeout=120)
    if r.returncode:
        raise Falha(f"git {args[0]} falhou")
    return r.stdout


def materializar(repo, sha, destino):
    """Grava cada blob rastreado do SHA em destino. Devolve a quantidade."""
    entradas = []
    for item in git(repo, "ls-tree", "-r", "-z", "--full-tree", sha).split(b"\0"):
        if not item:
            continue
        meta, caminho = item.split(b"\t", 1)
        modo, tipo, blob = meta.split()
        nome = caminho.decode("utf-8", "surrogateescape")
        if tipo != b"blob":
            raise Falha(f"entrada que não é arquivo (submódulo?): {nome}")
        if Path(nome).name in PROIBIDOS:
            raise Falha(f"configuração que silencia o scanner está rastreada: {nome}")
        entradas.append((nome, blob))
    for nome, blob in entradas:  # link simbólico vira arquivo com o texto do alvo
        arquivo = destino / nome
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_bytes(git(repo, "cat-file", "blob", blob.decode()))
    return len(entradas)


def scanner(binario, modo, alvo, trabalho, extra=()):
    """Roda o gitleaks com as regras padrão, fora da árvore. Devolve (código, log, achados)."""
    config = trabalho / "regras.toml"
    config.write_text("[extend]\nuseDefault = true\n", encoding="utf-8")
    relatorio = trabalho / "achados.json"
    relatorio.unlink(missing_ok=True)
    ambiente = {k: v for k, v in os.environ.items() if not k.startswith("GITLEAKS_")}
    r = subprocess.run(
        [str(binario), modo, "--config", str(config), "--gitleaks-ignore-path", str(trabalho),
         "--ignore-gitleaks-allow", "--redact=100", "--no-banner", "--no-color", "--log-level", "debug",
         "--exit-code", str(ACHOU), "--report-format", "json", "--report-path", str(relatorio), *extra, str(alvo)],
        cwd=trabalho, env=ambiente, capture_output=True, text=True, errors="replace", timeout=600)
    if r.returncode not in (0, ACHOU):
        raise Falha(f"scanner terminou com erro (código {r.returncode})")
    try:
        achados = json.loads(relatorio.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise Falha("scanner não gravou relatório legível")
    log = ANSI.sub("", r.stderr)
    if " ERR " in log:
        raise Falha("scanner registrou erro durante a varredura")
    return r.returncode, log, achados


def contagem(log, padrao):
    m = re.findall(padrao, log)
    return int(m[-1]) if m else 0


def controles(binario, trabalho):
    """O scanner tem de acusar um token sintético e aprovar um texto limpo."""
    alfabeto = string.ascii_letters + string.digits
    falso = "gh" + "p_" + "".join(secrets.choice(alfabeto) for _ in range(36))  # não é credencial
    for nome, texto, esperado in (("positivo", f'token = "{falso}"\n', ACHOU), ("negativo", "texto limpo\n", 0)):
        pasta = trabalho / f"controle-{nome}"
        pasta.mkdir()
        (pasta / "amostra.txt").write_text(texto, encoding="utf-8")
        codigo, log, achados = scanner(binario, "dir", pasta, trabalho)
        if codigo != esperado or bool(achados) != (esperado == ACHOU) or not contagem(log, r"scanned ~(\d+) bytes"):
            raise Falha(f"controle {nome} falhou")


def recusar(achados, onde):
    for a in achados:
        print(f"ACHADO {onde}: regra={a.get('RuleID')} arquivo={a.get('File')} linha={a.get('StartLine')}")
    raise Falha(f"{len(achados)} achado(s) em {onde}")


def varrer(binario, sha, repo="."):
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise Falha("SHA inválido")
    repo = Path(repo).resolve()
    binario = Path(binario).resolve()
    if not binario.is_file():
        raise Falha("scanner ausente")
    if git(repo, "rev-parse", "HEAD").decode().strip() != sha:
        raise Falha("o checkout não está no SHA pedido")
    if git(repo, "rev-parse", "--is-shallow-repository").decode().strip() != "false":
        raise Falha("histórico raso: use fetch-depth 0")
    with tempfile.TemporaryDirectory(prefix="segredos-") as tmp:
        trabalho = Path(tmp).resolve()
        arvore = trabalho / "arvore"
        arvore.mkdir()
        controles(binario, trabalho)
        arquivos = materializar(repo, sha, arvore)
        if not arquivos:
            raise Falha("zero arquivos na árvore")

        codigo, log, achados = scanner(binario, "dir", arvore, trabalho)
        pulados = sorted({p.strip().replace(f"{arvore}/", "") for p in re.findall(
            r"skipping (?:file|directory|empty file|symlink)[^\n]*?path=(\S+)", log)})
        bytes_varridos = contagem(log, r"scanned ~(\d+) bytes")
        if codigo or achados:
            recusar(achados, "árvore")
        if not bytes_varridos or len(pulados) >= arquivos:
            raise Falha("nada foi varrido na árvore")

        codigo, log, achados = scanner(binario, "git", repo, trabalho, extra=(f"--log-opts={sha}",))
        commits = contagem(log, r"(\d+) commits scanned")
        if codigo or achados:
            recusar(achados, "histórico")
        if not commits:
            raise Falha("zero commits varridos no histórico")

    for p in pulados:
        print(f"pulado pelas regras padrão: {p}")
    print(f"SEGREDOS sha={sha} arquivos={arquivos} pulados={len(pulados)} bytes={bytes_varridos} "
          f"commits={commits} controle_positivo=detectado controle_negativo=limpo achados=0")


def main(argv):
    if len(argv) != 3:
        print("uso: varrer_segredos.py GITLEAKS SHA", file=sys.stderr)
        return 2
    try:
        varrer(argv[1], argv[2])
    except (Falha, OSError, subprocess.TimeoutExpired) as e:
        print(f"SEGREDOS FALHOU: {e if isinstance(e, Falha) else e.__class__.__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
