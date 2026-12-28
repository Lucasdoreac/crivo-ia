# `crivo-ia`

Confere respostas de IA com regras fixas, sem pedir a outra IA que dê nota. Cada caso diz que formato a resposta precisa ter, o que ela não pode conter (como CPF, e-mail ou telefone) e quanto tempo e dinheiro pode gastar. No fim, compara com a rodada anterior e acusa o que piorou.

- **Especificação:** [SPEC.md](SPEC.md)
- **Página do projeto:** <https://lucasdoreac.github.io/crivo-ia/>
- **Portfólio:** <https://lucasdoreac.github.io/>

## Rodar

Precisa de Python 3.11 ou mais novo. Não tem dependência.

Com respostas já gravadas no arquivo (tempo e custo vêm do arquivo e o relatório avisa isso):

```bash
PYTHONPATH=src python3 -m crivo_ia avaliar exemplos/suite_minima.json
```

Rodando a IA de verdade. O `crivo-ia` manda cada entrada ao comando da suíte, **mede o tempo ele mesmo** e lê o custo que o comando devolve:

```bash
PYTHONPATH=src python3 -m crivo_ia avaliar exemplos/suite_executavel.json --executar   # sem rede, sem custo
PYTHONPATH=src python3 -m crivo_ia avaliar exemplos/suite_claude.json --executar       # usa o Claude Code já logado
```

Para comparar com a rodada anterior: `--formato json --saida base.json` numa rodada e `--baseline base.json` na seguinte. Sai com `2` quando algo reprova ou piora.

Testes: `uv sync --locked --python 3.12 && uv run --locked --python 3.12 pytest -q` (44 testes em 11/12/2026; resultado histórico).

A rotina `./provas/rodar.sh` sincroniza o ambiente por `uv sync --locked --python 3.12` e roda testes e provas locais sem chamadas a modelos ou serviços externos; em um host sem dependências, o uv pode baixar pacotes para o ambiente do projeto. A demo Harness² é opcional localmente: defina `HARNESS2_SRC` para um checkout de `google-research/harness2` no commit `6868817518876de8fd170c6a8354daca273b6191`. Sem a variável, essa prova é registrada como `INCONCLUSIVE`, sem bloquear as provas do Crivo. Consulte os [pré-requisitos e o exemplo de uso](docs/HARNESS2.md).

## O que confere

- **Formato:** campos obrigatórios, tipos, valores permitidos e limites numéricos. Contrato mal escrito reprova em vez de passar.
- **Conteúdo:** termos que precisam aparecer, termos proibidos e dado pessoal (e-mail, CPF com ou sem pontos, telefone com ou sem DDI). CPF sem pontos só conta se os dígitos verificadores baterem, para não confundir com número de pedido.
- **Tempo e custo:** teto por caso. Se há teto de custo e o comando não informa o custo, o caso reprova.
- **Piora:** caso que passava e agora falha, ou caso que sumiu da suíte. Suíte vazia reprova.

## Medições registradas (11/12/2026)

Estes são resultados históricos. A tabela abaixo não representa uma nova medição desta revisão; a repetição local atual está registrada em `docs/reproducao-2026-12-22.md`.

| Suíte | Resultado |
|---|---|
| `suite_claude.json`, 2 perguntas ao Claude Haiku pelo Claude Code | 2 de 2 aprovadas; P50 1.608 ms, P95 1.627 ms; custo informado US$ 0,0011 |
| `suite_executavel.json`, resposta fixa local | 1 de 1; 38,8 ms; US$ 0 |
| 10 respostas reais de IA gravadas, triagem de repositórios | 10 de 10 no contrato; uma alteração plantada e um caso removido foram acusados |

Os números da página antiga (127,5 ms e 138,8 ms) eram valores digitados no arquivo de exemplo, não medidos. O relatório agora diz quando tempo e custo foram medidos e quando só foram informados.

## Limites

- Não julga se a resposta está certa no sentido, só se segue as regras escritas no caso.
- Dado pessoal fora desses três formatos (nome, endereço, RG) passa.
- O custo é o que o comando informa; o `crivo-ia` não confere a fatura.
- Licença [MIT](LICENSE).
