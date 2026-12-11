# `crivo-ia`

Motor determinístico de **avaliação (`evals`), contratos estruturados, guardas de saída e portão de regressão** para fluxos com agentes e modelos de IA em integração contínua.

- **Especificação técnica:** [SPEC.md](SPEC.md)
- **Página do projeto:** [docs/index.html](docs/index.html) (`https://lucasdoreac.github.io/crivo-ia/`)
- **Portfólio principal:** [lucasdoreac.github.io](https://lucasdoreac.github.io/)

## O problema que resolve

Mudar uma instrução, modelo ou conector de IA pode quebrar contratos JSON, vazar dados pessoais ou dobrar latência e custo sem gerar erro de sintaxe. `crivo-ia` transforma cada critério em asserção reproduzível e compara a execução atual com uma linha de base (`baseline`) para barrar regressões antes do envio.

## Arquitetura

```text
Suíte JSON + Baseline ─┬─▶ contrato.py    (campos obrigatórios, tipos, limites)
                       ├─▶ invariantes.py (evidências, proibições, PII, ms e US$)
                       └─▶ motor.py       (P50, P95, custo total, regressões)
                                 │
                                 ▼
                           relatorio.py   (Texto · Markdown · JSON + código 0/2)
```

## Uso rápido (1 comando)

```bash
uv run --with pytest pytest -v
PYTHONPATH=src python3 -m crivo_ia.cli avaliar exemplos/suite_minima.json --formato markdown
```

## O que os testes verificam

| Caso | Módulo | Comportamento comprovado |
|---|---|---|
| Contrato + métricas | `contrato.py` / `motor.py` | Valida campos, tipos, P95 e taxa de aprovação |
| Invariantes e orçamento | `invariantes.py` | Acusa campo ausente, PII vazado e estouro de latência/custo |
| Regressão contra linha de base | `motor.py` / `cli.py` | Detecta queda em caso antes aprovado e retorna código `2` |

## Limitações declaradas

- Asserções são determinísticas sobre saídas gravadas ou geradas por adaptador externo; não substitui avaliação humana em tarefas abertas de estilo.
- Padrões de PII cobrem e-mail, CPF e telefone brasileiro.
- Licença: [MIT](LICENSE).
