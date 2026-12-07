# Contrato de entrada Excel — formato real

Arquivo de referência: `COLOCAÇÃO PACTO.xlsx`

## Aba

A aba esperada é:

`Planilha1`

## Cabeçalho exato

| Coluna | Tipo | Obrigatória |
|---|---|---|
| MUNICIPIO | texto | sim |
| POSIÇÃO | inteiro positivo | sim |
| MÊS | texto | sim |

## Exemplo

| MUNICIPIO | POSIÇÃO | MÊS |
|---|---:|---|
| BETANIA | 217 | JANEIRO |
| BURITI DOS MONTES | 100 | JANEIRO |
| CAMPO LARGO | 180 | JANEIRO |
| ... | ... | ... |
| TANQUE DO PIAUÍ | 104 | SETEMBRO |

## Observações importantes

- O arquivo real contém 12 municípios por mês.
- O arquivo contém o mês em cada linha.
- O ano não está no Excel; portanto, o ano deve ser informado no formulário.
- O sistema deve aceitar apenas os meses válidos de 1 a 12.
- O mês informado na interface, se usado, deve ser comparado ao conteúdo da coluna `MÊS`.
- `POSIÇÃO` deve ser inteiro positivo.
- Não aceitar município vazio.
- Não aceitar duas linhas para o mesmo município no mesmo mês.
- Não aceitar cabeçalhos alternativos silenciosamente: erros devem ser mostrados ao usuário.

## Normalização

Comparar cabeçalhos ignorando espaços extras e diferenças de maiúsculas/minúsculas, mas preservar o contrato documentado.

Normalizar nomes de municípios apenas para comparação. Preservar o nome original para auditoria.

Sugestão de aliases:
- `CAMPO LARGO` -> `CAMPO LARGO DO PIAUÍ`
- `IPIRANGA` -> `IPIRANGA DO PIAUÍ`

Esses aliases devem ser configuráveis, não hard-coded espalhados pela aplicação.
