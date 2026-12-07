# Especificação visual

O dashboard deve ser inspirado no relatório fornecido, sem precisar ser uma cópia pixel a pixel.

## Identidade

Paleta aproximada:
- azul-marinho para fundo/cabeçalhos;
- azul intenso para elementos de destaque;
- verde para evolução positiva;
- vermelho para evolução negativa;
- branco/cinza muito claro para cards;
- amarelo para destaques.

## Layout desktop

1. Cabeçalho:
   - título `EVOLUÇÃO DOS MUNICÍPIOS NO RANKING DE AGILIDADE`
   - subtítulo com período;
   - identificação JUCEPI/Pacto pelo Piauí.

2. Barra de filtros.

3. Cards de indicadores.

4. Área principal:
   - ranking/lista de municípios;
   - gráficos.

5. Área de destaque:
   - maior evolução;
   - maior queda;
   - período selecionado.

## Responsividade

Em telas menores:
- cards em uma coluna;
- filtros empilhados;
- ranking em tabela horizontalmente rolável;
- gráfico adaptado à largura.

## Gráficos

Use Chart.js.
- linha: posição ao longo dos meses;
- eixo Y invertido para que posição 1 apareça visualmente no topo;
- tooltip com mês e posição.

## Semáforo

- evolução > 0: verde;
- evolução < 0: vermelho;
- evolução = 0: neutro.

Evite depender apenas de cor; sempre mostrar o valor com sinal.

## Identidade aplicada

A referência visual atual é https://rankingmunicipal.jucepi.pi.gov.br/.
- Cabeçalho institucional: `#034ea2`.
- Ações e cabeçalho da tabela: `#0059b3`.
- Fundo: `#f5f7f9`; cards brancos, bordas leves e sombras discretas.
- Tipografia: Inter no conteúdo e Space Grotesk nos títulos de seções.
- Brasão e marca JUCEPI armazenados localmente.
- Rodapé: azul `#1e40af`.
- KPIs sem ícones, com espaço integral para os títulos.
- Gráficos individuais mantêm os pontos, valores anotados e linha azul `#1e40af`, igual ao rodapé.
- Filtros fixos, exportação, medalhas e ordenação por evolução continuam presentes.

- Rodapé com textos, links, ícones e créditos da referência; na base da página.
- Exportação com o SVG original `assets/export.svg`, sem recoloração; menu compacto com apenas “PDF” e “PNG”.
