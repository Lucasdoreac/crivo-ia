"""Pacote crivo-ia."""

from .modelos import CasoAvaliacao, RelatorioAvaliacao, ResultadoCaso
from .motor import avaliar_suite

__all__ = ["CasoAvaliacao", "RelatorioAvaliacao", "ResultadoCaso", "avaliar_suite"]
