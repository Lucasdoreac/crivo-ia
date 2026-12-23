# Reprodução local — 22/12/2026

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
