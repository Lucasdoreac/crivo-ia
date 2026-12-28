"""Prova de build do crivo-ia: sem publicar, sem rede além do que o uv precisar para o backend de build.

Passos (falham fechado):
1. confere que o commit exportado (HEAD) é o GITHUB_SHA do evento, quando ele existir;
2. exporta a árvore desse commit (não o WIP) para duas pastas limpas;
3. constrói wheel e sdist nas duas pastas com SOURCE_DATE_EPOCH fixo;
4. confere o wheel por bytes (reprodutível) e o sdist por conteúdo de arquivos (bytes do tar/gzip podem divergir);
5. confere o conteúdo do wheel (sem tests/, provas/, exemplos/, .github/, docs/);
6. instala o wheel num venv novo fora do repositório e roda o CLI real em duas suítes com resultado previsto;
7. grava evidência numa pasta NOVA (EVIDENCIA_DIR ou dist-evidencia/). Pasta existente e não vazia é recusada,
   nunca apagada.

Uso: python3 provas/build_pacote.py
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PROIBIDOS_NO_WHEEL = ("tests/", "provas/", "exemplos/", ".github/", "docs/")
TWINE = "twine==6.1.0"
PYTHON_SMOKE = "3.12"


def sh(args: list[str], cwd: Path, env: dict[str, str] | None = None) -> str:
    r = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=600, check=False)
    if r.returncode != 0:
        raise SystemExit(f"FALHA: {' '.join(args[:3])} (código {r.returncode}): {r.stderr.strip()[-800:]}")
    return r.stdout


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(1 << 16), b""):
            h.update(bloco)
    return h.hexdigest()


def preparar_evidencia(caminho: Path) -> Path:
    """Cria a pasta de evidência. Recusa existente e não vazia; nunca apaga nada."""
    if caminho.exists():
        if not caminho.is_dir():
            raise SystemExit(f"FALHA: {caminho} existe e não é diretório; não sobrescrevo")
        if any(caminho.iterdir()):
            raise SystemExit(f"FALHA: {caminho} já existe e não está vazio; escolha outra pasta (não apago)")
        return caminho
    caminho.mkdir(parents=True)
    return caminho


def conferir_commit(head: str, github_sha: str | None) -> None:
    """Em evento do GitHub, o commit construído precisa ser exatamente o GITHUB_SHA do evento."""
    if github_sha is not None and head != github_sha:
        raise SystemExit(f"FALHA: commit construído {head} difere do GITHUB_SHA {github_sha}")


def validar_saida_cli(codigo: int, stdout: str, esperado: dict[str, object]) -> dict[str, object]:
    """Confere semântica do relatório: exit, aprovado e contagens previstas pela fixture."""
    try:
        dados = json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"FALHA: saída do CLI não é JSON: {exc}")
    if not isinstance(dados, dict):
        raise SystemExit("FALHA: saída do CLI não é objeto JSON")
    campos = ("aprovado", "total_casos", "aprovados")
    for chave in campos:
        if chave not in dados:
            raise SystemExit(f"FALHA: saída do CLI sem a chave {chave!r}")
    if codigo != esperado["codigo"]:
        raise SystemExit(f"FALHA: exit {codigo}, previsto {esperado['codigo']}")
    for chave in campos:
        if dados[chave] != esperado[chave]:
            raise SystemExit(f"FALHA: {chave}={dados[chave]!r}, previsto {esperado[chave]!r}")
    return {"codigo": codigo, "aprovado": dados["aprovado"], "total_casos": dados["total_casos"],
            "aprovados": dados["aprovados"]}


def exportar_commit(destino: Path) -> None:
    dados = subprocess.run(["git", "archive", "--format=tar", "HEAD"], cwd=RAIZ, capture_output=True, check=True).stdout
    destino.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(dados)) as tar:
        tar.extractall(destino, filter="data")


def construir(fonte: Path, saida: Path, epoch: str) -> list[Path]:
    env = {**os.environ, "SOURCE_DATE_EPOCH": epoch, "PYTHONDONTWRITEBYTECODE": "1"}
    sh(["uv", "build", "--out-dir", str(saida)], cwd=fonte, env=env)
    # uv grava um .gitignore na pasta de saída: não é artefato.
    return sorted(p for p in saida.iterdir() if p.suffix == ".whl" or p.name.endswith(".tar.gz"))


def conteudo_sdist(sdist: Path, pasta: Path) -> dict[str, str]:
    """SHA256 de cada arquivo do sdist extraído. Compara conteúdo, não bytes do tar/gzip."""
    pasta.mkdir(parents=True)
    with tarfile.open(sdist, "r:gz") as tar:
        tar.extractall(pasta, filter="data")
    return {str(p.relative_to(pasta)): sha256(p) for p in sorted(pasta.rglob("*")) if p.is_file()}


def conferir_wheel(wheel: Path) -> list[str]:
    with zipfile.ZipFile(wheel) as z:
        nomes = z.namelist()
    ruins = [n for n in nomes if n.startswith(PROIBIDOS_NO_WHEEL)]
    if ruins:
        raise SystemExit(f"FALHA: wheel contém arquivos proibidos: {ruins[:5]}")
    if "crivo_ia/cli.py" not in nomes:
        raise SystemExit("FALHA: wheel sem crivo_ia/cli.py")
    return nomes


def _suite_com_saida_invalida(origem: Path, destino: Path) -> None:
    """Fixture de reprovação: troca a categoria do primeiro caso por valor fora do contrato."""
    dados = json.loads(origem.read_text(encoding="utf-8"))
    dados["casos"][0]["saida"]["categoria"] = "fora-do-contrato"
    destino.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


def smoke(wheel: Path, pasta: Path) -> dict[str, object]:
    venv = pasta / "venv"
    sh(["uv", "venv", str(venv), "--python", PYTHON_SMOKE, "--quiet"], cwd=RAIZ)
    py = venv / "bin" / "python"
    sh(["uv", "pip", "install", "--python", str(py), "--quiet", str(wheel)], cwd=RAIZ)
    trabalho = pasta / "trabalho"
    trabalho.mkdir()
    shutil.copy(RAIZ / "exemplos" / "suite_minima.json", trabalho / "suite_aprova.json")
    _suite_com_saida_invalida(RAIZ / "exemplos" / "suite_minima.json", trabalho / "suite_reprova.json")
    origem = sh([str(py), "-c", "import crivo_ia; print(crivo_ia.__file__)"], cwd=trabalho).strip()
    if not Path(origem).resolve().is_relative_to(venv.resolve()):
        raise SystemExit(f"FALHA: crivo_ia importado de fora do venv limpo: {origem}")
    cli = venv / "bin" / "crivo-ia"
    casos = {
        "suite_aprova.json": {"codigo": 0, "aprovado": True, "total_casos": 2, "aprovados": 2},
        "suite_reprova.json": {"codigo": 2, "aprovado": False, "total_casos": 2, "aprovados": 1},
    }
    resultado: dict[str, object] = {"origem_import": "venv_limpo"}
    for nome, esperado in casos.items():
        r = subprocess.run([str(cli), "avaliar", nome, "--formato", "json"], cwd=trabalho,
                           capture_output=True, text=True, timeout=120, check=False)
        resultado[nome] = validar_saida_cli(r.returncode, r.stdout, esperado)
    return resultado


def main() -> int:
    github_sha = os.environ.get("GITHUB_SHA") or None
    pr_head = os.environ.get("PR_HEAD_SHA") or None
    pr_base = os.environ.get("PR_BASE_SHA") or None
    epoch = sh(["git", "log", "-1", "--format=%ct"], cwd=RAIZ).strip()
    commit = sh(["git", "rev-parse", "HEAD"], cwd=RAIZ).strip()
    conferir_commit(commit, github_sha)
    evidencia = preparar_evidencia(Path(os.environ.get("EVIDENCIA_DIR", RAIZ / "dist-evidencia")))
    tmp = Path(tempfile.mkdtemp(prefix="crivo-build-"))
    try:
        construcoes: list[dict[str, str]] = []
        conteudos: list[dict[str, str]] = []
        arquivos_1: list[Path] = []
        for n in (1, 2):
            fonte = tmp / f"fonte{n}"
            exportar_commit(fonte)
            saidas = construir(fonte, tmp / f"dist{n}", epoch)
            if len(saidas) != 2:
                raise SystemExit(f"FALHA: esperado wheel e sdist, veio {[p.name for p in saidas]}")
            construcoes.append({p.name: sha256(p) for p in saidas})
            sdist = next(p for p in saidas if p.name.endswith(".tar.gz"))
            conteudos.append(conteudo_sdist(sdist, tmp / f"conteudo{n}"))
            if n == 1:
                arquivos_1 = saidas
        wheel = next(p for p in arquivos_1 if p.suffix == ".whl")
        if construcoes[0][wheel.name] != construcoes[1][wheel.name]:
            raise SystemExit(f"FALHA: wheel difere entre construções: {construcoes}")
        if conteudos[0] != conteudos[1]:
            raise SystemExit("FALHA: conteúdo do sdist difere entre construções")
        sdist_bytes_iguais = construcoes[0] == construcoes[1]
        nomes = conferir_wheel(wheel)
        sh(["uvx", "--from", TWINE, "twine", "check", "--strict", *[str(p) for p in arquivos_1]], cwd=RAIZ)

        for p in arquivos_1:
            shutil.copy(p, evidencia / p.name)
        smoke_info = smoke(evidencia / wheel.name, tmp / "limpo")

        artefatos = {p.name: sha256(p) for p in sorted(arquivos_1)}
        (evidencia / "SHA256SUMS").write_text("".join(f"{h}  {n}\n" for n, h in artefatos.items()), encoding="utf-8")
        relatorio = {
            "refs": {
                "pr_head": pr_head,
                "pr_base": pr_base,
                "merge_candidato_ou_push": github_sha,
                "commit_construido": commit,
                "conferido_contra_github_sha": github_sha is not None,
            },
            "source_date_epoch": epoch,
            "wheel_identico_em_bytes": True,
            "sdist_conteudo_identico": True,
            "sdist_identico_em_bytes": sdist_bytes_iguais,
            "build_backend": "setuptools (pin em pyproject.toml [build-system])",
            "artefatos": artefatos,
            "wheel_arquivos": len(nomes),
            "smoke": smoke_info,
            "ambiente": {"python": platform.python_version(), "sistema": platform.system(),
                         "uv": sh(["uv", "--version"], cwd=RAIZ).strip()},
            "limites": [
                "sdist: conteúdo idêntico, bytes do tar/gzip diferem entre construções; não é reprodutível em bytes",
                "setuptools é pinado, mas suas dependências de build transitivas (nenhuma hoje) não têm hash verificado",
                "não publicado no PyPI",
            ],
        }
        (evidencia / "relatorio.json").write_text(
            json.dumps(relatorio, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"ok": True, "commit": commit, "artefatos": artefatos}, ensure_ascii=False))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
