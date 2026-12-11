# Especificação · `crivo-ia`

## 1. Objetivo

Aprovar ou reprovar respostas de IA com regras escritas, reproduzíveis, e barrar a mudança que piora o que já funcionava. Ninguém dá nota: cada regra passa ou falha.

## 2. Fluxo

```text
suíte JSON ─▶ coleta.py (com --executar: roda o comando, mede o tempo, lê o custo)
                 │
                 ▼
     contrato.py      formato: campos, tipos, valores, limites
     invariantes.py   conteúdo: termos exigidos e proibidos, dado pessoal, teto de tempo e custo
     motor.py         P50, P95, custo total, comparação com a rodada anterior
                 │
                 ▼
     relatorio.py     texto · Markdown · JSON, dizendo se tempo e custo foram medidos ─▶ código 0 ou 2
```

## 3. Requisitos e testes que os provam

Os testes do núcleo ficam em `tests/test_crivo.py`.

| Código | Requisito | Teste |
|---|---|---|
| `RF-01` | Conferir formato pelo contrato; contrato mal escrito ou tipo desconhecido reprova. | `test_aprova_suite_valida_com_metricas`, `test_contrato_mal_escrito_ou_tipo_errado_nao_passa` |
| `RF-02` | Acusar e-mail, CPF (com ou sem pontos, conferindo os dígitos) e telefone; não confundir com números comuns. | `test_pega_dado_pessoal`, `test_nao_confunde_numero_comum`, `test_bloqueia_contrato_invalido_pii_e_orcamento` |
| `RF-03` | Com `--executar`, rodar o comando de verdade, medir o tempo e ler o custo; comando que falha reprova. | `test_mede_tempo_e_custo_de_verdade`, `test_comando_com_problema_reprova` |
| `RF-04` | Teto de custo sem custo conhecido reprova; relatório diz quando o custo não foi informado. | `test_teto_sem_custo_conhecido_reprova`, `test_relatorio_sem_custo` |
| `RF-05` | Comparar com a rodada anterior: caso que piorou ou sumiu reprova; suíte vazia e id repetido são recusados. | `test_detecta_regressao_contra_baseline_e_cli_retorna_2`, `test_caso_removido_e_acusado`, `test_suite_vazia_reprova`, `test_id_repetido_e_recusado` |

## 4. Requisitos não funcionais

- Só biblioteca padrão do Python 3.11 ou mais novo.
- O comando da suíte roda sem shell, com limite de tempo.

## 5. Medições

| Data | O que | Resultado |
|---|---|---|
| 11/12/2026 | `exemplos/suite_claude.json` com `--executar`, Claude Haiku | 2 de 2; P50 1.608 ms; P95 1.627 ms; US$ 0,0011 informado pelo Claude Code |
| 11/12/2026 | `exemplos/suite_executavel.json` com `--executar` | 1 de 1; 38,8 ms |
| 11/12/2026 | 10 respostas reais gravadas | 10 de 10; alteração plantada e caso removido acusados |
| 11/12/2026 | 7 formatos de dado pessoal | 7 acusados, incluindo CPF válido sem pontos |

## 6. Limites

- Não julga se a resposta faz sentido; só aplica as regras do caso.
- Dado pessoal fora de e-mail, CPF e telefone passa.
- O custo é o que o comando informa.

## 7. Páginas

- Projeto: <https://lucasdoreac.github.io/crivo-ia/>
- Portfólio: <https://lucasdoreac.github.io/trabalho/crivo-ia/>

## 8. Integração com Harness²

Em 11/12/2026, `tests/test_harness2.py` cobriu formato, dado pessoal, limites, medidas ausentes ou inválidas, entrega ausente e seleção incompleta. O juiz conta um critério por grupo de regras. A comparação lista por base cada critério que passou a falhar. Na demonstração oficial, as quatro seleções passaram e as quatro alterações plantadas foram detectadas. A rotina completa passou com 44 testes. [Detalhes e reprodução](docs/HARNESS2.md).
