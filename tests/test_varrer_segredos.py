"""O portão de segredos, com um scanner falso: o binário real e os controles rodam na CI."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("varrer_segredos", RAIZ / ".github/scripts/varrer_segredos.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)

# Acusa a marca "ghp_" nos arquivos do alvo; BYTES e COMMITS vêm de arquivos ao lado do binário.
FALSO = r'''#!/usr/bin/env python3
import json, pathlib, sys
modo, alvo = sys.argv[1], pathlib.Path(sys.argv[-1])
aqui = pathlib.Path(__file__).parent
relatorio = pathlib.Path(sys.argv[sys.argv.index("--report-path") + 1])
ler = lambda nome, padrao: (aqui / nome).read_text() if (aqui / nome).exists() else padrao
arquivos = [p for p in alvo.rglob("*") if p.is_file() and ".git" not in p.parts] if modo == "dir" else []
achados = [{"RuleID": "falsa", "File": p.name, "StartLine": 1} for p in arquivos
           if "ghp_" in p.read_text(errors="replace") and not (aqui / "cego").exists()]
if modo == "git":
    sys.stderr.write(f"INF {ler('commits', '2')} commits scanned.\n")
sys.stderr.write(f"INF scanned ~{ler('bytes', '10')} bytes (10 bytes) in 1ms\n")
relatorio.write_text(json.dumps(achados))
sys.exit(2 if achados else 0)
'''


class Portao(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.repo = self.base / "repo"
        self.repo.mkdir()
        self.bin = self.base / "gitleaks"
        self.bin.write_text(FALSO)
        self.bin.chmod(0o755)
        self.git("init", "-q")
        self.commit("a.txt", "limpo\n")

    def git(self, *args):
        base = ["git", "-C", str(self.repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        return subprocess.run([*base, *args], check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, nome, texto):
        (self.repo / nome).write_text(texto)
        self.git("add", "-A")
        self.git("commit", "-qm", nome)
        self.sha = self.git("rev-parse", "HEAD")

    def falha(self, trecho, sha=None):
        with self.assertRaisesRegex(V.Falha, trecho):
            V.varrer(self.bin, sha or self.sha, self.repo)

    def test_arvore_limpa_passa_e_nao_le_o_nao_rastreado(self):
        (self.repo / "solto.txt").write_text("ghp_nao_rastreado")
        V.varrer(self.bin, self.sha, self.repo)

    def test_achado_na_arvore_falha(self):
        self.commit("b.txt", "ghp_sintetico\n")
        self.falha("achado.*árvore")

    def test_arvore_de_merge_e_varrida(self):
        principal = self.git("branch", "--show-current")
        self.git("switch", "-qc", "lado")
        self.commit("b.txt", "ghp_sintetico\n")
        self.git("switch", "-q", principal)
        self.commit("c.txt", "x\n")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "lado")
        self.sha = self.git("rev-parse", "HEAD")
        self.falha("achado.*árvore")

    def test_zero_arquivos_bytes_ou_commits_falha(self):
        (self.base / "commits").write_text("0")
        self.falha("zero commits")
        (self.base / "bytes").write_text("0")
        self.falha("controle")
        self.git("rm", "-q", "a.txt")
        self.git("commit", "-qm", "vazio")
        (self.base / "bytes").unlink()
        self.falha("zero arquivos", self.git("rev-parse", "HEAD"))

    def test_scanner_que_nao_detecta_falha(self):
        (self.base / "cego").write_text("")
        self.falha("controle positivo")

    def test_entrada_invalida_falha(self):
        self.falha("SHA inválido", "HEAD")
        self.falha("não está no SHA", "0" * 40)
        self.bin.unlink()
        self.falha("scanner ausente")

    def test_configuracao_que_silencia_falha(self):
        self.commit(".gitleaksignore", "x\n")
        self.falha("silencia")


if __name__ == "__main__":
    unittest.main()
