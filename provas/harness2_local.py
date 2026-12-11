"""Executa a demonstração oficial e julga suas seleções com o crivo."""
import json
import tempfile
from pathlib import Path

from harness2.cli.demo import main as demo
from harness2.core.judge import judge_selections
from harness2.demo import DemoAdapter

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
