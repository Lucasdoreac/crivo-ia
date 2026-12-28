"""Executa a demonstração oficial e julga suas seleções com o crivo."""
import json
import importlib
import os
import subprocess
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PIN_REPO, PIN_REVISAO = (RAIZ / "provas/harness2-pin.txt").read_text(encoding="utf-8").splitlines()
FONTE = Path(os.environ.get("HARNESS2_SRC", "")).resolve()


def git(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(FONTE), *args], text=True).strip()


def carregar_harness2():
    remoto = git("remote", "get-url", "origin").removesuffix(".git")
    esperado = PIN_REPO.removesuffix(".git")
    if remoto.startswith("git@github.com:"):
        remoto = "https://github.com/" + remoto.removeprefix("git@github.com:")
    if remoto != esperado or git("rev-parse", "HEAD") != PIN_REVISAO:
        raise RuntimeError("HARNESS2_SRC não corresponde ao repositório e revisão fixados.")
    if git("status", "--porcelain", "--untracked-files=all"):
        raise RuntimeError("HARNESS2_SRC contém alterações rastreadas ou arquivos não rastreados.")

    harness2 = importlib.import_module("harness2")
    if not Path(harness2.__file__).resolve().is_relative_to(FONTE):
        raise RuntimeError("O módulo harness2 foi importado de fora de HARNESS2_SRC.")
    demo = importlib.import_module("harness2.cli.demo").main
    judge_selections = importlib.import_module("harness2.core.judge").judge_selections
    DemoAdapter = importlib.import_module("harness2.demo").DemoAdapter
    return demo, judge_selections, DemoAdapter


def executar_prova():
    demo, judge_selections, DemoAdapter = carregar_harness2()

    from crivo_ia.harness2 import JuizCrivo, Regras


    def exigir(condicao, mensagem):
        if not condicao:
            raise RuntimeError(mensagem)


    with tempfile.TemporaryDirectory() as pasta:
        raiz = Path(pasta)
        exigir(demo(["--output", pasta, "--k", "2"]) == 0, "A demonstração falhou.")
        # Uma instância separada fornece o leitor oficial da entrega para o juiz.
        leitor = DemoAdapter(raiz / "leitor")
        juiz = JuizCrivo(leitor, {t: Regras() for t in leitor.tasks()})
        resumos = list((raiz / "runs").glob("*/*/summary.json"))
        comparacoes = 0
        for arquivo in resumos:
            resumo = json.loads(arquivo.read_text())
            for modo, selecao in resumo["selections"].items():
                linha, = judge_selections(juiz, [selecao])
                exigir(linha.graded and linha.all_pass, "Entrega real reprovada.")
                exigir(not juiz.comparar(resumo, modo)["piorou"], "Piora inesperada.")
                comparacoes += 1
                entrega = Path(selecao["chosen_run_dir"]) / "answer.txt"
                original = entrega.read_bytes()
                try:
                    entrega.write_text("contato@example.org")
                    perdas = juiz.comparar(resumo, modo)["perdas_por_base"]
                    exigir(perdas == {b: ["sem_dado_pessoal"] for b in ("base1", "base2")}, "Piora omitida.")
                finally:
                    entrega.write_bytes(original)
        exigir(len(resumos) == 2 and comparacoes == 4, "Seleções incompletas.")
        print("2 tarefas, 4 seleções aprovadas, 4 alterações detectadas contra as duas bases.")


if __name__ == "__main__":
    executar_prova()
