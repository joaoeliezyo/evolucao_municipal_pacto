# PRD — Dashboard de Agilidade do Pacto pelo Piauí

## Objetivo

Transformar o relatório visual de evolução dos municípios em um dashboard web atualizável por importação de Excel.

## Funcionalidades MVP

### Dashboard
- selecionar ano e mês;
- mostrar os 12 municípios;
- ordenar pela posição atual;
- exibir posição atual, posição anterior e evolução;
- gráfico histórico por município;
- ranking das maiores evoluções;
- destaque da maior evolução positiva;
- indicação de queda/subida conforme a regra do ranking.

### Importação
- upload `.xlsx`;
- informar ano de referência;
- opcionalmente informar mês;
- ler a aba `Planilha1`;
- validar cabeçalhos;
- validar municípios;
- validar posições;
- validar mês;
- impedir duplicidade do mesmo município no mesmo período;
- substituir a competência se ela já existir, mediante confirmação;
- registrar data/hora da importação.

## Regras de negócio

A menor posição é a melhor.

Para um município:
`evolução = posição_anterior - posição_atual`

Assim:
- posição 100 -> 50 = +50 posições;
- posição 20 -> 40 = -20 posições;
- posição 8 -> 5 = +3 posições.

Não existe evolução para o primeiro período disponível de um município.

## Municípios identificados na planilha real

- BETANIA
- BURITI DOS MONTES
- CAMPO LARGO
- COCAL DOS ALVES
- CORONEL JOSÉ DIAS
- CRISTINO CASTRO
- IPIRANGA
- JERUMENHA
- MONSENHOR GIL
- SÃO JOSÉ DO PEIXE
- SÃO JOSÉ DO PIAUÍ
- TANQUE DO PIAUÍ

O sistema deve armazenar um nome canônico de exibição. Se necessário, aliases poderão ser cadastrados posteriormente, por exemplo `CAMPO LARGO` -> `CAMPO LARGO DO PIAUÍ`.

## Critérios de aceite

Uma importação de janeiro a setembro de 2026 deve resultar em 108 registros de posições.

Para setembro de 2026:
- JERUMENHA: agosto 97 -> setembro 31 = +66
- SÃO JOSÉ DO PIAUÍ: 35 -> 2 = +33
- IPIRANGA: 21 -> 4 = +17
- CRISTINO CASTRO: 8 -> 5 = +3
- COCAL DOS ALVES: 11 -> 26 = -15
- MONSENHOR GIL: 10 -> 29 = -19
- CORONEL JOSÉ DIAS: 29 -> 54 = -25
- BURITI DOS MONTES: 20 -> 53 = -33
- BETANIA: 36 -> 73 = -37
- SÃO JOSÉ DO PEIXE: 23 -> 64 = -41
- TANQUE DO PIAUÍ: 41 -> 104 = -63
- CAMPO LARGO: 65 -> 152 = -87
