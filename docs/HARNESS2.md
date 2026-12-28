# Julgar a entrega depois da seleção

Em 11/12/2026, o crivo foi ligado ao método `score(run_dir, task_id)` do protocolo `BenchmarkAdapter`. O adaptador da tarefa sabe onde está a entrega e como extrair seu texto. O crivo aplica regras a esse texto e devolve a contagem no formato que o juiz do Harness² já lê.

## Onde o código confirma o encaixe

- O artigo descreve a composição por contraste sem gabarito. O código impede que o parecer do juiz entre no contexto do modelo. Por isso, o crivo atua depois que a escolha está gravada. [Artigo](https://arxiv.org/abs/2610.14224) e [proteção do contexto, linhas 454–488](https://github.com/google-research/harness2/blob/6868817518876de8fd170c6a8354daca273b6191/harness2/core/context.py#L454-L488).
- O protocolo define a entrega em texto e reserva a pontuação para depois da seleção. O juiz guarda o resultado bruto, lê `n_passed`, `n_criteria` e `all_pass`, e distingue falha do juiz de uma entrega reprovada. [Protocolo, linhas 226–250](https://github.com/google-research/harness2/blob/6868817518876de8fd170c6a8354daca273b6191/harness2/core/spec.py#L226-L250) e [juiz, linhas 65–99](https://github.com/google-research/harness2/blob/6868817518876de8fd170c6a8354daca273b6191/harness2/core/judge.py#L65-L99).
- A seleção grava o diretório escolhido e o resumo identifica cada base da tarefa. Isso permite dizer exatamente qual regra se perdeu mesmo se outro critério melhorou. [Seleção, linhas 588–602](https://github.com/google-research/harness2/blob/6868817518876de8fd170c6a8354daca273b6191/harness2/core/schedule.py#L588-L602) e [bases, linhas 673–683](https://github.com/google-research/harness2/blob/6868817518876de8fd170c6a8354daca273b6191/harness2/core/schedule.py#L673-L683).

## Uso em Python

Antes desta integração, o crivo lia casos de sua própria suíte. Agora também pode receber o leitor de entregas de um adaptador e as regras por identificador de tarefa. Com um adaptador já inicializado e o dicionário de um `summary.json` concluído, use os mesmos registros da seleção:

```python
from harness2.core.judge import judge_selections
from crivo_ia.harness2 import JuizCrivo, Regras

juiz = JuizCrivo(adaptador, {resumo["task_id"]: Regras()})
linhas = judge_selections(juiz, list(resumo["selections"].values()))
comparacao = juiz.comparar(resumo, "seq")
print(comparacao["perdas_por_base"])
```

Por padrão, os dois critérios são entrega com texto e ausência de CPF, telefone ou e-mail detectável. Um contrato acrescenta um critério de formato para o objeto JSON inteiro. Cada teto acrescenta um critério. A opção `medidas` recebe uma função do diretório da execução para um dicionário com `latencia_ms` e/ou `custo_usd`. Medida ausente ou inválida aparece como nula e reprova seu teto. Na demonstração, as duas medidas ficaram desconhecidas. O teste dos limites usa valores controlados. A nota expõe os critérios e as medidas, sem copiar a entrega. [Formato numérico do JSON, RFC 8259 §6](https://www.rfc-editor.org/rfc/rfc8259#section-6).

## Repetir a prova

Execute `./provas/rodar.sh` com Python 3.12 e uv. O script sincroniza o projeto por `uv sync --locked --python 3.12`; pytest vem do grupo `dev` registrado em `pyproject.toml` e `uv.lock`, sem depender de cache prévio. A prova Harness² é opcional no uso local: sem `HARNESS2_SRC`, o script imprime `INCONCLUSIVE` e executa as provas do Crivo. Para a prova integral, `HARNESS2_SRC` precisa apontar para um checkout Git de `https://github.com/google-research/harness2.git` no commit `6868817518876de8fd170c6a8354daca273b6191`. O script confere remoto e SHA antes de importar. A demo determinística usa diretórios temporários, não chama serviços de modelo e não precisa de credenciais. No CI, o checkout upstream é feito em diretório temporário do runner.

Em 11/12/2026, no Mac M1, passaram 44 testes e os 9 casos da prova de dados pessoais. A prova nova chamou a entrada oficial da demonstração com `k=2`, leu 2 resumos e julgou 4 seleções pelos modos paralelo e sequencial. As 4 passaram. Ao inserir um e-mail em cada entrega escolhida, o crivo identificou a perda do critério contra cada uma das 2 bases. Os arquivos temporários são descartados.

## Alcance

A prova cobre entregas textuais. Os adaptadores de produção ainda precisam definir suas regras, a extração de texto e a origem das medidas por execução. O comando oficial `harness2-judge` escolhe seus próprios adaptadores. Para usá-lo diretamente, o método `score` do adaptador escolhido precisaria delegar ao crivo. A prova chama a mesma função de julgamento que esse comando usa. A correção aritmética, a qualidade semântica e o julgamento de tarefas com modelos pagos ficaram fora da medição. [Comando oficial, linhas 174–196](https://github.com/google-research/harness2/blob/6868817518876de8fd170c6a8354daca273b6191/harness2/cli/judge.py#L174-L196).
