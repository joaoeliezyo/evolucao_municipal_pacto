# Arquitetura

## Stack e estrutura implementada

Python 3.12+, FastAPI, Jinja2, SQLAlchemy e SQLite. O openpyxl lê o Excel
diretamente, sem pandas. Chart.js é servido localmente; Playwright com
Chrome/Chromium gera PNG e PDF.

```text
app/
  main.py                    # inicialização, rotas HTML e API
  database.py                # conexão SQLite e sessões
  models.py                  # modelo SQLAlchemy
  schemas.py                 # resposta da API de importação
  services/
    import_service.py        # validação e persistência transacional
    ranking_service.py       # posições, evolução, KPIs e históricos
    export_service.py        # relatório HTML/SVG e renderização
  templates/
    base.html
    dashboard.html
    imports.html
    municipio.html
    macros.html
    report.html
    partials/
      indicators.html
      positions.html
  static/
    styles.css
    report.css
    dashboard.js
    filters.js
    exports.js
    brand/
    fonts/
    vendor/
assets/                      # medalhas e ícones SVG
tests/                       # importação, ranking e exportação
data/
  app.db                     # banco local, ignorado no Git
```

As rotas estão concentradas em `app/main.py`; não existe a pasta
`app/routers/` prevista inicialmente.

## Rotas

| Método | Caminho | Responsabilidade |
|---|---|---|
| GET | `/`, `/dashboard` | Dashboard com filtros de ano, mês e município |
| GET | `/municipios/{municipio_id}` | Histórico completo de um município |
| GET | `/imports` | Formulário e competências armazenadas |
| POST | `/imports` | Validação do arquivo e criação da revisão |
| POST | `/imports/confirm` | Consumo da revisão e gravação transacional |
| GET | `/imports/confirm` | Redirecionamento ao dashboard |
| POST | `/api/imports` | Validação ou importação via multipart |
| GET | `/api/exports/{formato}` | ZIP de três PNGs ou PDF pesquisável de três páginas |

Arquivos locais são servidos por `/static` e `/assets`.
A documentação interativa da API está em `/docs`.

## Fluxos

### Importação

`Excel -> validação openpyxl -> revisão temporária SQLite -> confirmação -> transação`

A revisão guarda o arquivo, ano e mês por 30 minutos, identificada por token.
A confirmação revalida o arquivo e consome o token na mesma transação que grava
as posições. Uma falha desfaz o consumo e a gravação, permitindo nova tentativa
dentro do prazo. Revisões expiradas são removidas na próxima validação.

A substituição exige autorização explícita e afeta apenas as competências do
arquivo. Após confirmar, uma resposta HTTP 303 abre o dashboard no último mês
importado, evitando reenviar o formulário ao atualizar a página.

### Dashboard

`SQLite -> ranking_service -> Jinja2 -> Chart.js`

A comparação usa o mês imediatamente anterior, incluindo a virada do ano.
Sem registro anterior, a evolução fica sem comparação. A ordenação considera
evolução decrescente, posição atual crescente e nome como desempate final.
Tabela, cards e medalhas seguem esse ranking; as medalhas são calculadas antes
do filtro de município. Gráficos anuais vão até o mês selecionado.

### Exportação

`Filtros atuais -> ranking_service -> HTML com SVG -> Chrome/Chromium -> PNG/PDF`

Três páginas 16:10: KPIs; tabela e histórico; gráficos individuais.
PNG é entregue em ZIP com três imagens de 1600 × 1000. O PDF preserva textos
pesquisáveis e gráficos vetoriais. Fontes e imagens são incorporadas localmente.
A geração usa diretórios temporários, bloqueia requisições externas e permite
até duas renderizações simultâneas por processo.

## Persistência

`app/models.py` é a fonte do esquema. As tabelas são criadas automaticamente
no início da aplicação com `Base.metadata.create_all(engine)`; não há migrações
versionadas. `03_MODELO_DADOS.sql` documenta o DDL equivalente para SQLite.

- `municipios`: id, nome original, nome de exibição único e ativo.
- `periodos`: id, ano, mês numérico (1–12), data de importação e arquivo.
  Restrição única `(ano, mes)`; não existe coluna `mes_numero`.
- `posicoes`: id, município, período e posição positiva.
  Restrição única `(municipio_id, periodo_id)` e índices das duas chaves.
- `importacoes_pendentes`: token, nome do arquivo, ano, mês selecionado,
  conteúdo binário e expiração em timestamp Unix.

Chaves estrangeiras são ativadas em cada conexão. Datas de importação usam UTC;
a data de geração dos relatórios usa America/Fortaleza.
O banco padrão é `data/app.db`; `DATABASE_URL` permite escolher outro SQLite.
`create_all` não altera tabelas já existentes quando o modelo muda.

## Execução e verificação

Comandos de instalação e execução estão no README. A exportação exige navegador
instalado ou `EXPORT_BROWSER_PATH` configurado. Testes utilizam bancos temporários
e não dependem dos dados do banco local.

Aliases configuráveis de municípios permanecem como possibilidade futura.
Publicação e homologação no ambiente definitivo estão pendentes.
