"""Juiz determinístico para usar após a seleção do Harness²."""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .contrato import validar_contrato
from .invariantes import achar_pii


class Entregas(Protocol):
    def delivered(self, run_dir: Path) -> bool: ...
    def deliverable_text(self, run_dir: Path) -> str: ...


@dataclass(frozen=True)
class Regras:
    contrato: dict | None = None
    bloquear_pii: bool = True
    max_ms: float | None = None
    max_custo_usd: float | None = None

    def __post_init__(self):
        for teto in (self.max_ms, self.max_custo_usd):
            if teto is not None and not _medida_valida(teto):
                raise ValueError("O teto precisa ser um número finito e não negativo.")


def _medida_valida(valor):
    return type(valor) in (int, float) and math.isfinite(valor) and valor >= 0


def _constante_invalida(valor):
    raise ValueError("Constante fora da especificação JSON.")


class JuizCrivo:
    """Implementa score para core.judge. A extração da entrega cabe ao adaptador."""

    def __init__(
        self,
        adaptador: Entregas,
        regras: Mapping[str, Regras],
        medidas: Callable[[Path], Mapping[str, float]] | None = None,
    ):
        self.adaptador = adaptador
        self.regras = regras
        self.medidas = medidas

    def score(self, run_dir: Path, task_id: str) -> dict:
        regra = self.regras[task_id]
        if not run_dir.is_dir():
            raise FileNotFoundError("Diretório da execução indisponível.")
        entregue = self.adaptador.delivered(run_dir)
        texto = self.adaptador.deliverable_text(run_dir) if entregue else ""
        criterios = {"entrega": bool(texto.strip())}
        objeto = None
        if regra.contrato is not None or regra.bloquear_pii:
            try:
                objeto = json.loads(texto, parse_constant=_constante_invalida)
            except ValueError:
                pass
        if regra.contrato is not None:
            criterios["formato"] = isinstance(objeto, dict) and not validar_contrato(objeto, regra.contrato)
        if regra.bloquear_pii:
            conteudo = json.dumps(objeto, ensure_ascii=False) if objeto is not None else texto
            criterios["sem_dado_pessoal"] = criterios["entrega"] and not achar_pii(conteudo)
        medidas = self.medidas(run_dir) if self.medidas else {}
        observadas = {}
        for nome, teto in (("latencia_ms", regra.max_ms), ("custo_usd", regra.max_custo_usd)):
            valor = medidas.get(nome)
            observadas[nome] = valor if _medida_valida(valor) else None
            if teto is not None:
                criterios[nome] = observadas[nome] is not None and valor <= teto
        return {
            "n_passed": sum(criterios.values()),
            "n_criteria": len(criterios),
            "all_pass": all(criterios.values()),
            "criterios": criterios,
            "medidas": observadas,
        }

    def comparar(self, resumo: dict, modo: str) -> dict:
        """Lista critérios perdidos pelo escolhido em relação a cada base da tarefa."""
        tarefa = resumo["task_id"]
        selecao = resumo["selections"][modo]
        if not selecao["ok"] or selecao["task_id"] != tarefa or not resumo["base"]:
            raise ValueError("Comparação exige seleção concluída e bases da mesma tarefa.")

        def pontuar(registro, campo):
            caminho = registro.get(campo)
            if not caminho:
                raise ValueError("Registro sem diretório da execução.")
            return self.score(Path(caminho), tarefa)

        final = pontuar(selecao, "chosen_run_dir")
        perdas = {}
        for base in resumo["base"]:
            anterior = pontuar(base, "run_dir")
            perdas[base["label"]] = [
                nome for nome, passou in anterior["criterios"].items()
                if passou and not final["criterios"][nome]
            ]
        return {"final": final, "perdas_por_base": perdas, "piorou": any(perdas.values())}
