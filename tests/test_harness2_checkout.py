"""Contrato de identidade do checkout Harness², sem acessar o upstream real."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "provas/harness2_local.py"
SPEC = importlib.util.spec_from_file_location("harness2_local", SCRIPT)
HARNESS2_LOCAL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HARNESS2_LOCAL)


def git(pasta: Path, *args: str) -> str:
    return subprocess.check_output(["git", "-C", str(pasta), *args], text=True).strip()


def checkout_sintetico(pasta: Path) -> str:
    """Cria um Git temporário com o repositório fixado como origin.

    O SHA real do pin não existe neste repositório sintético; por isso o teste
    substitui PIN_REVISAO pelo HEAD sintético.
    """
    git(pasta, "init", "-q")
    git(pasta, "config", "user.name", "Fixture")
    git(pasta, "config", "user.email", "fixture@example.invalid")
    git(pasta, "remote", "add", "origin", HARNESS2_LOCAL.PIN_REPO)
    (pasta / "fixture.py").write_text("valor = 1\n")
    git(pasta, "add", "fixture.py")
    git(pasta, "commit", "-qm", "fixture sintética")
    return git(pasta, "rev-parse", "HEAD")


class IdentidadeCheckoutTest(unittest.TestCase):
    def setUp(self):
        self._fonte = HARNESS2_LOCAL.FONTE
        self._revisao = HARNESS2_LOCAL.PIN_REVISAO
        self._temporario = tempfile.TemporaryDirectory()
        self.pasta = Path(self._temporario.name) / "harness2"
        self.pasta.mkdir()
        HARNESS2_LOCAL.FONTE = self.pasta
        HARNESS2_LOCAL.PIN_REVISAO = checkout_sintetico(self.pasta)

    def tearDown(self):
        HARNESS2_LOCAL.FONTE = self._fonte
        HARNESS2_LOCAL.PIN_REVISAO = self._revisao
        self._temporario.cleanup()

    def test_checkout_limpo_passa_a_validacao_de_wip(self):
        self.assertEqual(git(self.pasta, "status", "--porcelain", "--untracked-files=all"), "")
        # Passa pela validação de identidade e WIP; a falha esperada é só o módulo harness2 ausente.
        with self.assertRaises(ModuleNotFoundError):
            HARNESS2_LOCAL.carregar_harness2()

    def test_recusa_alteracao_rastreada(self):
        (self.pasta / "fixture.py").write_text("valor = 2\n")
        with self.assertRaisesRegex(RuntimeError, "alterações rastreadas ou arquivos não rastreados"):
            HARNESS2_LOCAL.carregar_harness2()

    def test_recusa_arquivo_nao_rastreado(self):
        (self.pasta / "extra.py").write_text("valor = 2\n")
        with self.assertRaisesRegex(RuntimeError, "alterações rastreadas ou arquivos não rastreados"):
            HARNESS2_LOCAL.carregar_harness2()


if __name__ == "__main__":
    unittest.main()
