"""Testes das garantias do build: pasta de evidência não destrutiva, commit = GITHUB_SHA, semântica do CLI."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "provas"))
import build_pacote as B  # noqa: E402

ESPERADO = {"codigo": 0, "aprovado": True, "total_casos": 2, "aprovados": 2}
ESPERADO_REPROVA = {"codigo": 2, "aprovado": False, "total_casos": 2, "aprovados": 1}


class EvidenciaNaoDestrutiva(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_cria_pasta_nova(self):
        alvo = self.base / "evidencia"
        self.assertEqual(B.preparar_evidencia(alvo), alvo)
        self.assertTrue(alvo.is_dir())

    def test_aceita_pasta_existente_vazia(self):
        alvo = self.base / "vazia"
        alvo.mkdir()
        self.assertEqual(B.preparar_evidencia(alvo), alvo)

    def test_recusa_pasta_nao_vazia_e_preserva_conteudo(self):
        alvo = self.base / "existente"
        alvo.mkdir()
        arquivo = alvo / "prova-anterior.txt"
        arquivo.write_text("não pode sumir", encoding="utf-8")
        with self.assertRaises(SystemExit):
            B.preparar_evidencia(alvo)
        self.assertEqual(arquivo.read_text(encoding="utf-8"), "não pode sumir")

    def test_recusa_arquivo_no_lugar_da_pasta(self):
        alvo = self.base / "arquivo"
        alvo.write_text("x", encoding="utf-8")
        with self.assertRaises(SystemExit):
            B.preparar_evidencia(alvo)
        self.assertEqual(alvo.read_text(encoding="utf-8"), "x")

    def test_script_nao_usa_rmtree_sobre_evidencia(self):
        fonte = (RAIZ / "provas" / "build_pacote.py").read_text(encoding="utf-8")
        self.assertNotIn("rmtree(evidencia", fonte)
        self.assertNotIn("rmtree(caminho", fonte)


class CommitEGithubSha(unittest.TestCase):
    def test_commit_igual_ao_github_sha_passa(self):
        B.conferir_commit("a" * 40, "a" * 40)

    def test_commit_diferente_do_github_sha_falha(self):
        with self.assertRaises(SystemExit):
            B.conferir_commit("a" * 40, "b" * 40)

    def test_sem_github_sha_nao_confere(self):
        B.conferir_commit("a" * 40, None)


class SemanticaDoCli(unittest.TestCase):
    def _saida(self, **kw):
        d = {"aprovado": True, "total_casos": 2, "aprovados": 2, "regressoes": [], "resultados": []}
        d.update(kw)
        return json.dumps(d)

    def test_aprovacao_prevista_passa(self):
        r = B.validar_saida_cli(0, self._saida(), ESPERADO)
        self.assertTrue(r["aprovado"])

    def test_reprovacao_prevista_passa(self):
        saida = self._saida(aprovado=False, aprovados=1)
        r = B.validar_saida_cli(2, saida, ESPERADO_REPROVA)
        self.assertEqual(r["aprovados"], 1)

    def test_exit_diferente_do_previsto_falha(self):
        with self.assertRaises(SystemExit):
            B.validar_saida_cli(2, self._saida(), ESPERADO)

    def test_aprovado_trocado_falha_mesmo_com_exit_certo(self):
        with self.assertRaises(SystemExit):
            B.validar_saida_cli(0, self._saida(aprovado=False), ESPERADO)

    def test_contagem_trocada_falha(self):
        with self.assertRaises(SystemExit):
            B.validar_saida_cli(0, self._saida(aprovados=1), ESPERADO)

    def test_json_invalido_ou_sem_chave_falha(self):
        with self.assertRaises(SystemExit):
            B.validar_saida_cli(0, "não é json", ESPERADO)
        with self.assertRaises(SystemExit):
            B.validar_saida_cli(0, json.dumps({"aprovado": True}), ESPERADO)
        with self.assertRaises(SystemExit):
            B.validar_saida_cli(0, json.dumps([1, 2]), ESPERADO)

    def test_fixture_de_reprovacao_troca_so_a_saida(self):
        with tempfile.TemporaryDirectory() as d:
            destino = Path(d) / "suite.json"
            B._suite_com_saida_invalida(RAIZ / "exemplos" / "suite_minima.json", destino)
            dados = json.loads(destino.read_text(encoding="utf-8"))
            self.assertEqual(dados["casos"][0]["saida"]["categoria"], "fora-do-contrato")
            self.assertEqual(dados["casos"][1]["saida"], json.loads(
                (RAIZ / "exemplos" / "suite_minima.json").read_text(encoding="utf-8"))["casos"][1]["saida"])


if __name__ == "__main__":
    unittest.main()
