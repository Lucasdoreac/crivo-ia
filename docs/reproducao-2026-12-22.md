# Reprodução local — 22/12/2026

## Checkpoint portátil — 28/12/2026

- Base confirmada: `main` em `3ef3fa394d313719ae11035a0e49036182904371`; branch isolado `portabilidade-ci-20261228` criado dessa base. O checkout `~/gh-personal/repos/crivo-ia` no ramo `pypi` contém cinco WIPs e não foi tocado.
- Mudanças limitadas a testes, provas, dependência de desenvolvimento, CI e documentação. A CLI de produção não mudou.
- `pytest>=8.3,<9` está no grupo `dev`; `uv.lock` fixa `pytest 8.4.2` e suas dependências. Comando de ambiente: `uv sync --locked --python 3.12`.
- `provas/rodar.sh` não usa cache offline nem caminho absoluto de Mac. Sem `HARNESS2_SRC`, as provas do Crivo e a CLI rodam e a prova Harness² é marcada `INCONCLUSIVE`. Com a variável, remoto e SHA são verificados antes da importação.
- Harness²: repositório `google-research/harness2`, pin `6868817518876de8fd170c6a8354daca273b6191`; a demo usa editor determinístico, sem chamadas de modelo. O job de CI clona esse pin em `$RUNNER_TEMP` e é separado das provas do Crivo.
- Prova nova `provas/cli_subprocess.py`: subprocesso real da CLI em diretório temporário; uma fixture sintética aprova (`exit 0`) e uma regressão injetada reprova e é identificada (`exit 2`).
- CI público do PR candidato #4, implementação SHA `e0a363554d52e087260c2c944ad7f4b79a3aa0b1`, run `52341837627`: `success` nos dois jobs (`check`, `harness2`). Ambiente observado: Ubuntu 24.04, Python 3.12.16, uv 0.11.19 x86_64 Linux. `uv sync --locked --python 3.12` terminou com exit 0; pytest terminou com exit 0 e 44 testes passaram em 1,04 s. A CLI sintética aprovou um caso (exit 0), captou a regressão intencional (exit 2) e a prova terminou exit 0; PII: 9/9. Harness² no pin conferido: 2 tarefas, 4 seleções aprovadas e 4 alterações sintéticas detectadas contra as duas bases; job exit 0. Essa é prova em runner público limpo, não em macOS. O PR permanece draft e não foi mesclado.
- No Mac, pytest não está instalado no Python 3.9.6 do sistema nem no Python 3.12.13 encontrado por uv; `.venv` do projeto não existe. Não instalei dependências por limite de espaço. CLI sintética e prova PII foram executadas diretamente com Python 3.9.6. Limites: não mede semântica de resposta de modelo, custo real, serviço autenticado nem execução Harness² em macOS.
- Aviso não bloqueante do CI: versões usadas de `actions/checkout`, `actions/setup-python` e `astral-sh/setup-uv` anunciaram transição de Node 20 para Node 24; o runner forçou Node 24 e ambos os jobs passaram. Revisitar versões de actions como manutenção futura.

## Identificação

- Repositório: `https://github.com/Lucasdoreac/crivo-ia`
- Revisão auditada: `7d6491d7aae0a1b355017d862e6df51d701e9189`
- Harness²: `google-research/harness2`, revisão `6868817518876de8fd170c6a8354daca273b6191`
- Ambiente: macOS, Python 3.12.13 na demonstração Harness² e Python 3.13.13 no `uv run`; `uv` offline com dependências em cache.
- Execução externa: nenhuma chamada paga a modelo. A prova Harness² usa a demo local determinística.

## Resultados reproduzidos

Com `HARNESS2_SRC=/private/tmp/harness2-crivo-ia ./provas/rodar.sh`:

- 44 testes passaram em 1,19 s.
- Prova de PII: 9/9 casos corretos.
- Demo Harness² local: 2 tarefas, 4 seleções aprovadas e 4 alterações sintéticas detectadas contra as duas bases.

O script grava a demo em diretório temporário e remove as entregas ao terminar. A latência e o custo da demo Harness² permanecem desconhecidos; esses valores controlados não são medições de modelo. `git diff --check` passou após os ajustes documentais.

## Reexecução CLI local

`PYTHONPATH=src python3.12 -m crivo_ia avaliar exemplos/suite_executavel.json --executar` aprovou 1/1. Nesta execução, o crivo mediu 120,1 ms e informou US$ 0,000000. A medição varia por máquina e execução; o número histórico de 38,8 ms não se repetiu e não deve ser tratado como constante.

## Divergências e limites

- Sem `PYTHONPATH=src`, `python3.12 -m crivo_ia ...` falha com `No module named crivo_ia`. Os exemplos de README já usam `PYTHONPATH=src`; o comando sem variável não é suportado pelo checkout não instalado.
- A prova integral falha se o checkout Harness² não estiver presente no caminho indicado. O clone foi obtido em `/private/tmp` e fixado na revisão registrada acima.
- Não reproduzi `suite_claude.json`: depende de Claude Code autenticado, faz chamadas externas e pode gerar custo. Os resultados de Claude e a tabela de 10 respostas gravadas permanecem registros históricos, não resultados desta rodada.
- A rotina de testes e Harness² passou no Mac local; isso não confirma qualidade semântica das respostas, precisão em dados reais, custo conciliado com fatura, integração do comando de produção `harness2-judge`, nem desempenho em outros ambientes.

## Texto para o TCC

### Confiabilidade de um componente auxiliar de avaliação

O Crivo IA foi avaliado como componente auxiliar para verificar contratos explícitos em saídas de sistemas baseados em modelos de linguagem. Seu escopo é determinístico: valida formato, invariantes de conteúdo, padrões limitados de dados pessoais, limites informados de tempo e custo e regressões em relação a uma linha de base. A aprovação indica conformidade com as regras codificadas, não correção semântica, adequação ambiental ou qualidade global da resposta.

Na reprodução de 22 de dezembro de 2026, a revisão `7d6491d7aae0a1b355017d862e6df51d701e9189` passou 44 testes automatizados e 9 casos de identificação de dados pessoais. Uma demonstração local do Harness², fixada na revisão `6868817518876de8fd170c6a8354daca273b6191`, produziu duas tarefas e quatro seleções aprovadas; quatro alterações sintéticas introduzidas nas entregas foram detectadas como perdas de critério frente às bases. A suíte executável local também aprovou uma resposta e mediu latência de 120,1 ms nessa execução. Esses números descrevem uma rodada e não constituem garantia de desempenho.

A avaliação não incluiu chamadas pagas ou comparação semântica com especialistas. O custo da demo Harness² não foi medido, e a suíte de Claude permaneceu sem reprodução por depender de uma integração externa autenticada. A prova de regressão demonstra que as regras detectam as violações construídas para os casos avaliados; não estima falsos negativos para violações não representadas. O detector de PII cobre e-mail, CPF e telefone nos formatos testados, não todas as categorias de informação pessoal.

Em um estudo ambiental, o Crivo pode atuar como controle auxiliar de formato e requisitos declarados em sínteses de dados públicos, enquanto a validade substantiva deve ser avaliada separadamente por protocolo humano ou referência rotulada. A pesquisa deve documentar origem e licença dos dados, critérios e avaliadores, acordo entre avaliadores, variação entre execuções e limites de uso. Não se deve interpretar a taxa de aprovação determinística como acurácia ambiental ou evidência de benefício público.

## Gate de identidade do checkout Harness²

`provas/harness2_local.py` recusa `HARNESS2_SRC` quando o `origin` não é o repositório fixado, o `HEAD` não é a revisão fixada ou há alterações rastreadas ou arquivos não rastreados no checkout. Esse gate não modifica o checkout upstream. O script agora executa a prova somente sob `if __name__ == "__main__"`, para que o teste possa importar o gate sem rodar a demonstração.

- EVAL local, sem instalar dependências: `python3 -I tests/test_harness2_checkout.py` passou 3/3 (checkout limpo chega à importação; alteração rastreada e arquivo não rastreado são recusados). O teste usa Git temporário e substitui `PIN_REVISAO` pelo HEAD sintético, porque o SHA real não existe nesse repositório.
- A prova positiva em checkout limpo real e a suíte pytest rodam no CI público do SHA do PR.
- Limite: o gate cobre WIP rastreado e não rastreado do checkout indicado por `HARNESS2_SRC`. Não cobre arquivos ignorados por `.gitignore`, `.pyc`, nem integridade de objetos Git além do HEAD.
