# Checklist de testes

## Excel

- [x] abre `COLOCAÇÃO PACTO.xlsx`
- [x] encontra `Planilha1`
- [x] reconhece os três cabeçalhos
- [x] identifica 12 municípios por mês
- [x] identifica JANEIRO a SETEMBRO
- [x] rejeita posição vazia
- [x] rejeita posição não numérica
- [x] rejeita posição <= 0
- [x] rejeita município duplicado na mesma competência
- [x] rejeita cabeçalho inválido
- [x] valida ano informado

## Confirmação da importação

- [x] abrir dashboard na competência importada após confirmar
- [x] atualizar dashboard sem reenviar a importação
- [x] confirmar sem selecionar ou enviar o arquivo novamente
- [x] preservar arquivo e ano revisados
- [x] exigir confirmação explícita para substituir competências
- [x] impedir nova confirmação da mesma revisão
- [x] tratar revisão expirada com mensagem clara
- [x] manter revisão disponível após rollback

## Banco

- [x] cria SQLite
- [x] grava municípios
- [x] grava períodos
- [x] grava posições
- [x] impede duplicidade
- [x] reimportação substitui somente a competência selecionada
- [x] rollback em caso de erro

## Cálculo

- [x] primeiro mês sem evolução
- [x] 97 -> 31 = +66
- [x] 35 -> 2 = +33
- [x] 21 -> 4 = +17
- [x] 65 -> 152 = -87

## Dashboard

- [x] filtro de ano
- [x] filtro de mês
- [x] filtro de município
- [x] ranking
- [x] cards
- [x] gráfico histórico — dados, marcação e carregamento Chart.js verificados
- [x] detalhe do município
- [x] layout responsivo — Chrome headless em 1440 e 390 pixels

## Homologação

- [x] revisar visualmente desktop e largura de celular em navegador
- [x] servir Chart.js localmente, com licença MIT, sem dependência de CDN
- [x] conferir dados até o mês selecionado e tooltips no Chrome headless

Verificação: 32 testes automatizados passaram. Na prévia do dashboard com a planilha
real, os 13 gráficos carregaram no Chrome headless, sem transbordamento horizontal
da página nas duas larguras verificadas.

## Exportação

- [x] três PNGs de 1600 × 1000 no ZIP
- [x] PDF de três páginas em 16:10
- [x] texto pesquisável no PDF, incluindo nomes e gráficos
- [x] exportação segue ano, mês e município selecionados
- [x] primeiro mês sem comparação não impede exportação
- [x] mensagens para filtros inválidos, período vazio e navegador indisponível
- [x] downloads pelo botão no servidor real
- [x] filtros e botão fixos em desktop e celular
- [x] menu móvel cabe na tela e fecha com Escape

## Estado para publicação

- [x] implementação salva no commit local `b612ae5`
- [x] 32 testes executados novamente com sucesso antes do commit
- [x] arquivos e pastas de ferramentas de IA excluídos pelo .gitignore
- [x] arquitetura e SQL alinhados com a implementação atual
- [x] resumo de continuidade registrado em `08_ESTADO_PROJETO.md`
- [ ] enviar commits ao GitHub — push bloqueado por falta de autenticação HTTPS
- [ ] publicar a aplicação no ambiente definitivo
- [ ] homologar importação, dashboard e exportações no ambiente definitivo

A revisão visual local marcada acima não substitui a homologação no servidor
de destino. Aliases configuráveis de municípios são uma possibilidade futura,
sem bloquear o uso da planilha atual.
