# Especificação técnica · `crivo-ia`

## 1. Resumo e posicionamento (Engenharia de IA · 2026–2027)

`crivo-ia` é um **motor determinístico de avaliação e portão de regressão para sistemas com agentes e modelos de IA**. Em vez de aprovar entregas porque "a resposta pareceu boa", ele verifica contratos estruturais (campos e tipos obrigatórios), invariantes de segurança (bloqueio de dados pessoais vazados, fatos obrigatórios e termos proibidos), orçamentos de latência e custo, e compara os resultados contra uma linha de base (`baseline`) antes de liberar uma mudança em integração contínua.

### Por que este repositório existe (pesquisa de mercado)
- Na triagem técnica de engenharia de IA para 2026–2027, demonstrações visuais simples de conversa com API não geram confiança; equipes contratam quem domina **avaliação contínua (`evals`), contratos estruturados, controle de custo/latência P95, guardas contra vazamento e bloqueio automático em Pull Request**.
- O projeto materializa o princípio central do estudo de caso de verificação cruzada: impedir que o próprio modelo aprove seu trabalho sem asserções objetivas e comparação com histórico.

## 2. Público e casos de uso

| Público | Problema resolvido | Forma de uso |
|---|---|---|
| Times colocando agentes em produção | Regressões silenciosas após mudar instrução, modelo ou ferramenta | Comparação `--baseline` bloqueante em CI |
| Liderança técnica e CTOs | Gastos imprevisíveis e latência alta sem visibilidade por caso | Orçamento máximo de latência (ms) e custo por caso |
| Recrutadores e clientes B2B | Prova concreta de rigor em confiabilidade e qualidade de IA | Tabela de avaliação reproduzível em Markdown e JSON |

## 3. Arquitetura e fluxo

```text
[Suíte de casos JSON] + [Linha de base opcional]
                 │
                 ▼
      ┌──────────────────────┐
      │   Motor de execução  │
      └──────────┬───────────┘
                 │
       ┌─────────┴─────────┐
       ▼                   ▼
[contrato.py]      [invariantes.py]
campos, tipos,     fatos, proibições,
limites numéricos  PII, custo e ms
       └─────────┬─────────┘
                 │
                 ▼
      ┌──────────────────────┐
      │ Comparador + Relato  │ -> Taxa aprovação · Latência P95 · Custo total
      └──────────────────────┘ -> Bloqueia se houver regressão ou falha (código 2)
```

## 4. Requisitos funcionais

| Código | Requisito | Módulo | Verificação |
|---|---|---|---|
| `RF-01` | Validar saídas estruturadas contra contrato declarativo (campos obrigatórios, tipos esperados, enumerações e limites numéricos). | `contrato.py` | `tests/test_crivo.py` |
| `RF-02` | Checar invariantes de conteúdo e segurança na saída textual ou estruturada: presença de evidências obrigatórias, ausência de termos proibidos e detecção de vazamento de PII (e-mail, CPF, telefone). | `invariantes.py` | `tests/test_crivo.py` |
| `RF-03` | Validar orçamentos individuais de latência (`max_ms`) e custo (`max_custo_usd`) e calcular métricas agregadas (taxa de aprovação, latência P50 e P95, custo acumulado). | `motor.py` | `tests/test_crivo.py` |
| `RF-04` | Comparar resultados com uma linha de base (`baseline`) e acusar regressão quando a taxa de aprovação cair ou um caso anteriormente aprovado falhar. | `motor.py` | `tests/test_crivo.py` |
| `RF-05` | Exportar tabela técnica em Markdown (pronta para PR), JSON e resumo no terminal com código de saída `0` ou `2`. | `relatorio.py` / `cli.py` | `tests/test_crivo.py` |

## 5. Requisitos não-funcionais

- **Execução determinística e sem chave externa em CI:** todas as regras de contrato, PII, orçamento e regressão rodam localmente em Python 3.11+ sem custo de API por execução.
- **Extensibilidade:** casos carregam saída já gravada para avaliação determinística ou podem ser alimentados por qualquer executor externo que gere o JSON padronizado.

## 6. Limitações declaradas

- A avaliação semântica aberta depende de o executor externo preencher critérios objetivos ou usar o protocolo de saída estruturada.
- Detecção de PII segue padrões estruturados comuns (e-mail, CPF, telefone) e não substitui revisão jurídica de dados sensíveis não padronizados.

## 7. Ligação com o portfólio principal

- Página própria em [docs/index.html](docs/index.html) (`https://lucasdoreac.github.io/crivo-ia/`).
- Integrada ao portfólio principal e ao currículo em `https://lucasdoreac.github.io/trabalho/crivo-ia/` e `https://lucasdoreac.github.io/cv/`.
