"""Modelos de avaliação e métricas do crivo-ia."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class CasoAvaliacao:
    """Um caso da suíte com resposta observada, contrato e invariantes."""

    id: str
    entrada: str
    saida: Any
    latencia_ms: float
    custo_usd: float | None
    contrato: dict[str, Any] = field(default_factory=dict)
    invariantes: dict[str, Any] = field(default_factory=dict)
    max_ms: float | None = None
    max_custo_usd: float | None = None
    medido: bool = False
    erro: str = ""


@dataclass(frozen=True)
class ResultadoCaso:
    """Resultado individual da verificação de um caso."""

    id: str
    aprovado: bool
    falhas: list[str]
    latencia_ms: float
    custo_usd: float | None
    medido: bool = False

    def para_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class RelatorioAvaliacao:
    """Resumo consolidado da execução de uma suíte e comparação com baseline."""

    suite: str
    resultados: list[ResultadoCaso]
    taxa_aprovacao: float
    latencia_p50_ms: float
    latencia_p95_ms: float
    custo_total_usd: float
    regressoes: list[str] = field(default_factory=list)

    @property
    def origem(self) -> str:
        """Diz se tempo e custo foram medidos agora ou copiados do arquivo da suíte."""
        return "medidos nesta execução" if self.resultados and all(r.medido for r in self.resultados) else "informados no arquivo, não medidos"

    @property
    def aprovado(self) -> bool:
        return bool(self.resultados) and len(self.regressoes) == 0 and all(r.aprovado for r in self.resultados)

    def para_dict(self) -> dict[str, Any]:
        return {
            "suite": self.suite,
            "aprovado": self.aprovado,
            "tempo_e_custo": self.origem,
            "total_casos": len(self.resultados),
            "aprovados": sum(1 for r in self.resultados if r.aprovado),
            "taxa_aprovacao": round(self.taxa_aprovacao, 4),
            "latencia_p50_ms": round(self.latencia_p50_ms, 2),
            "latencia_p95_ms": round(self.latencia_p95_ms, 2),
            "custo_total_usd": round(self.custo_total_usd, 6),
            "regressoes": self.regressoes,
            "resultados": [r.para_dict() for r in self.resultados],
        }
