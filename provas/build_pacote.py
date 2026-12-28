"""Prova de build do crivo-ia: sem publicar, sem rede além do que o uv precisar para o backend de build.

Passos (falham fechado):
1. exporta a árvore do commit HEAD (não o WIP) para duas pastas limpas;
2. constrói wheel e sdist nas duas pastas com SOURCE_DATE_EPOCH fixo;
3. compara SHA256 das duas construções (reprodutibilidade);
4. confere o conteúdo do wheel (sem tests/, provas/, exemplos/, .github/);
5. instala o wheel num venv novo fora do repositório e roda o CLI real numa suíte copiada;
6. grava evidência em dist-evidencia/ (artefatos, SHA256SUMS, relatorio.json).

Uso: python3 provas/build_pacote.py   (pasta de evidência: EVIDENCIA_DIR ou dist-evidencia/)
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
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PROIBIDOS_NO_WHEEL = ("tests/", "provas/", "exemplos/", ".github/", "docs/")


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


def hashes_do_conteudo_sdist(sdist: Path, pasta: Path) -> dict[str, str]:
    """SHA256 de cada arquivo do sdist extraído: compara o conteúdo ignorando bytes do tar/gzip."""
    pasta.mkdir(parents=True)
    with tarfile.open(sdist, "r:gz") as tar:
        tar.extractall(pasta, filter="data")
    return {str(p.relative_to(pasta)): sha256(p) for p in sorted(pasta.rglob("*")) if p.is_file()}


def conferir_wheel(wheel: Path) -> list[str]:
    import zipfile

    with zipfile.ZipFile(wheel) as z:
        nomes = z.namelist()
    ruins = [n for n in nomes if n.startswith(PROIBIDOS_NO_WHEEL)]
    if ruins:
        raise SystemExit(f"FALHA: wheel contém arquivos proibidos: {ruins[:5]}")
    if not any(n == "crivo_ia/cli.py" for n in nomes):
        raise SystemExit("FALHA: wheel sem crivo_ia/cli.py")
    return nomes


def smoke(wheel: Path, pasta: Path) -> dict[str, object]:
    pasta.mkdir(parents=True)
    venv = pasta / "venv"
    sh(["uv", "venv", str(venv), "--python", "3.12", "--quiet"], cwd=pasta)
    py = venv / "bin" / "python"
    sh(["uv", "pip", "install", "--python", str(py), "--quiet", str(wheel)], cwd=pasta)
    trabalho = pasta / "trabalho"
    trabalho.mkdir()
    shutil.copy(RAIZ / "exemplos" / "suite_minima.json", trabalho / "suite.json")
    origem = sh([str(py), "-c", "import crivo_ia, sys; print(crivo_ia.__file__)"], cwd=trabalho).strip()
    if not Path(origem).resolve().is_relative_to(venv.resolve()):
        raise SystemExit(f"FALHA: crivo_ia importado de fora do venv limpo: {origem}")
    cli = venv / "bin" / "crivo-ia"
    r = subprocess.run([str(cli), "avaliar", "suite.json", "--formato", "json"], cwd=trabalho,
                       capture_output=True, text=True, timeout=120, check=False)
    if r.returncode not in (0, 2):
        raise SystemExit(f"FALHA: CLI retornou {r.returncode}: {r.stderr.strip()[-400:]}")
    json.loads(r.stdout)  # saída precisa ser JSON válido
    return {"origem_import": "venv_limpo", "codigo_cli": r.returncode, "saida_json_valida": True}


def main() -> int:
    epoch = sh(["git", "log", "-1", "--format=%ct"], cwd=RAIZ).strip()
    commit = sh(["git", "rev-parse", "HEAD"], cwd=RAIZ).strip()
    evidencia = Path(os.environ.get("EVIDENCIA_DIR", RAIZ / "dist-evidencia"))
    if evidencia.exists():
        shutil.rmtree(evidencia)
    evidencia.mkdir(parents=True)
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
            conteudos.append(hashes_do_conteudo_sdist(sdist, tmp / f"conteudo{n}"))
            if n == 1:
                arquivos_1 = saidas
        wheel_1 = next(p for p in arquivos_1 if p.suffix == ".whl")
        if construcoes[0][wheel_1.name] != construcoes[1][wheel_1.name]:
            raise SystemExit(f"FALHA: wheel difere entre construções: {construcoes}")
        if conteudos[0] != conteudos[1]:
            raise SystemExit("FALHA: conteúdo do sdist difere entre construções")
        sdist_bytes_iguais = construcoes[0] == construcoes[1]
        wheels = [wheel_1]
        nomes = conferir_wheel(wheels[0])
        sh(["uvx", "--from", "twine==6.1.0", "twine", "check", "--strict", *[str(p) for p in arquivos_1]], cwd=RAIZ)

        for p in arquivos_1:
            shutil.copy(p, evidencia / p.name)
        sums = "".join(f"{sha256(p)}  {p.name}\n" for p in sorted(evidencia.iterdir()))
        (evidencia / "SHA256SUMS").write_text(sums, encoding="utf-8")

        smoke_info = smoke(evidencia / wheels[0].name, tmp / "limpo")

        relatorio = {
            "commit": commit,
            "source_date_epoch": epoch,
            "wheel_identico_em_bytes": True,
            "sdist_conteudo_identico": True,
            "sdist_identico_em_bytes": sdist_bytes_iguais,
            "artefatos": {p.name: sha256(p) for p in sorted(evidencia.iterdir()) if p.name != "SHA256SUMS"
                          and p.name != "relatorio.json"},
            "wheel_arquivos": len(nomes),
            "smoke": smoke_info,
            "ambiente": {"python": platform.python_version(), "sistema": platform.system(),
                         "uv": sh(["uv", "--version"], cwd=RAIZ).strip()},
            "limites": [
                "build backend setuptools não está no uv.lock (requires do pyproject, isolado)",
                "não publicado no PyPI; não assinado pelo projeto além da atestação do workflow",
            ],
        }
        (evidencia / "relatorio.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                                  encoding="utf-8")
        print(json.dumps({"ok": True, "commit": commit, "artefatos": relatorio["artefatos"]}, ensure_ascii=False))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
