import json

import pytest

from crivo_ia.harness2 import JuizCrivo, Regras


class Leitor:
    def delivered(self, run_dir):
        return (run_dir / "resposta").is_file()

    def deliverable_text(self, run_dir):
        return (run_dir / "resposta").read_text()


def test_formato_privacidade_e_orcamentos(tmp_path):
    regra = Regras({"obrigatorios": ["total"]}, max_ms=15, max_custo_usd=0)
    medidas = {"latencia_ms": 15, "custo_usd": 0}
    juiz = JuizCrivo(Leitor(), {"t": regra}, lambda pasta: medidas)
    resposta = tmp_path / "resposta"
    resposta.write_text('{"total": 0}')
    assert juiz.score(tmp_path, "t")["n_passed"] == 5
    resposta.write_text(r'{"contato":"ana\u0040example.org"}')
    medidas.update(latencia_ms=16, custo_usd=0.1)
    nota = juiz.score(tmp_path, "t")
    assert nota["n_passed"] == 1
    assert nota["n_criteria"] == 5
    assert "example.org" not in json.dumps(nota)


@pytest.mark.parametrize("valor", [None, -1, True, float("nan"), float("inf")])
def test_medida_desconhecida_ou_invalida(tmp_path, valor):
    juiz = JuizCrivo(Leitor(), {"t": Regras(max_ms=5)}, lambda p: {"latencia_ms": valor})
    (tmp_path / "resposta").write_text("ok")
    nota = juiz.score(tmp_path, "t")
    assert nota["medidas"]["latencia_ms"] is None
    assert not nota["criterios"]["latencia_ms"]


@pytest.mark.parametrize("texto", ["[]", '{"a":NaN}', "texto"])
def test_exige_objeto_json(tmp_path, texto):
    (tmp_path / "resposta").write_text(texto)
    juiz = JuizCrivo(Leitor(), {"t": Regras(contrato={})})
    assert not juiz.score(tmp_path, "t")["criterios"]["formato"]


def test_sem_entrega_e_sem_execucao(tmp_path):
    juiz = JuizCrivo(Leitor(), {"t": Regras()})
    assert juiz.score(tmp_path, "t")["n_passed"] == 0
    with pytest.raises(FileNotFoundError):
        juiz.score(tmp_path / "ausente", "t")


def test_selecao_incompleta(tmp_path):
    juiz = JuizCrivo(Leitor(), {"t": Regras()})
    resumo = {"task_id": "t", "selections": {"seq": {"ok": False}}, "base": []}
    with pytest.raises(ValueError):
        juiz.comparar(resumo, "seq")
