# Histórico de mudanças

As alterações ainda não publicadas ficam na primeira seção. Datas de commits anteriores registram o histórico existente do repositório; não representam versões publicadas.

## Não publicado

Atualizado em 07/12/2026.

### Interface e acessibilidade

- Aplicação do design de `novo_design.html`, com Tailwind compilado, fontes Red Hat Text, Radio Canada Big e Fira Code e ícones locais acompanhados das licenças.
- Substituição do gráfico geral de linhas pela evolução acumulada em barras horizontais. O cálculo usa a primeira posição válida no ano e a posição do mês selecionado; municípios com menos de dois registros ficam sem comparação.
- Ordenação das barras por evolução e escala ajustada separadamente aos valores positivos e negativos, sem eixo X ou linhas verticais.
- Organização dos indicadores em oito cards, preservando a contagem dos municípios estáveis, e históricos mensais com área preenchida.
- Atualização dos rótulos da tabela municipal para Mês, Posição no mês anterior, Posição no mês e Variação mensal.
- Ajuste de margens, tipografia, alinhamento do cabeçalho e alturas dos cards de posições e evolução acumulada.
- Aplicação da logo institucional com fundo transparente no cabeçalho e no lado esquerdo do rodapé, com as informações à direita.
- Revisão da hierarquia de títulos, regiões semânticas, associações de formulários e cabeçalhos de tabelas.
- Inclusão de tabelas textuais acessíveis para os históricos e de descrições completas das barras. Navegação por teclado, foco no conteúdo e fechamento dos tooltips com Escape.
- Apresentação dos nomes dos municípios separada dos valores armazenados no banco.

### Exportações

- Reutilização dos componentes e estilos atuais do dashboard nos relatórios PDF e PNG.
- Preservação das três páginas: indicadores; posições e evolução acumulada; históricos municipais.
- PDF com texto pesquisável e gráficos vetoriais e ZIP com três imagens de 1600 × 1000 px.
- Fontes e logo incorporadas ao relatório, sem download de recursos externos durante a geração.
- Exibição permanente das posições inicial e atual, situação e valores mensais, independentemente dos tooltips.
- Identificação de Teresina no rodapé e manutenção do fuso IANA `America/Fortaleza`.

### Docker, operação e documentação

- Dockerfile com Python 3.12, dependências de execução fixadas, Chromium headless shell e dados de fuso horário.
- Execução como usuário sem privilégios, com UID/GID `10001`, um worker e healthcheck HTTP/banco.
- Compose local e Stack Portainer com volume SQLite persistente, publicação em localhost por padrão e parada de até 60 segundos.
- Restrição do contexto de build a arquivos de execução, excluindo dados, configurações pessoais e temporários.
- Organização dos SVGs em `app/static/assets/`, preservando a rota `/assets` e o conteúdo dos arquivos movidos.
- Atualização do README e dos guias de desenvolvimento, uso, implantação, backup e restauração.
- Expansão do `.gitignore` para ambientes Python, caches, bancos, backups, cobertura, logs, exportações e travas de planilhas. Arquivos de instrução e históricos locais de IA permanecem fora da entrega.

### Validação

- Suíte com 55 testes, incluindo importação, ranking, filtros, segurança, semântica, healthcheck e exportações reais.
- Inspeção visual de PDF/PNG e verificação da responsividade e navegação por teclado.
- Build Docker validado em Python 3.12/Linux amd64, com importação de 132 registros, geração de PDF/PNG e preservação dos dados após recriar um container isolado.
- Verificação de que bancos locais, ambientes virtuais, credenciais, caches e artefatos de execução não fazem parte dos arquivos destinados ao versionamento.

## 2026-10-12

- Cabeçalhos de segurança, validações das importações Excel e testes de segurança — commit `9656e18`.

## 2026-10-02

- Entrega inicial da implementação — commit `95001d1`.
- Inicialização do repositório — commit `2d6a121`.
