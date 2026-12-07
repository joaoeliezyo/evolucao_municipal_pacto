# Arquitetura e manutenção

## Visão geral

O sistema é um monólito Python com HTML renderizado no servidor. Uvicorn atende o FastAPI; Jinja2 produz as páginas; o JavaScript aplica filtros e desenha gráficos com Chart.js. Fontes, imagens e bibliotecas da interface são locais. Não há etapa de compilação de frontend nem serviço de banco separado.

```text
Navegador / proxy
       |
       v
app/main.py -- templates/ + static/
       |
       +-- import_service.py  -> valida Excel e grava transações
       +-- ranking_service.py -> consulta histórico e calcula indicadores
       +-- export_service.py  -> HTML/SVG -> Chromium -> PDF ou ZIP/PNG
       |
       v
models.py + database.py -> SQLite em data/app.db
```

## Módulos

| Arquivo | O que manter nele |
| --- | --- |
| `app/main.py` | Rotas, parâmetros HTTP, respostas, contexto dos templates e ciclo de vida |
| `app/database.py` | URL SQLite, engine, sessões e ativação de chaves estrangeiras |
| `app/models.py` | Esquema ORM e restrições de integridade |
| `app/schemas.py` | Contrato JSON da importação |
| `app/services/import_service.py` | Nomes aceitos, meses, limites, parser e persistência |
| `app/services/ranking_service.py` | Comparações, desempates, filtros e séries históricas |
| `app/services/export_service.py` | SVGs e geração de relatórios pelo Playwright |
| `app/templates/` | HTML da interface e do relatório |
| `app/static/` | CSS, scripts, Chart.js, fontes, identidade visual e SVGs |

Mantenha regras de negócio nos serviços e tratamento HTTP nas rotas. O código usa caminhos relativos ao módulo Python, permitindo iniciar o servidor sem depender do diretório corrente para localizar templates e recursos.

## Dados e transações

| Tabela | Conteúdo e garantias |
| --- | --- |
| `municipios` | Nome original, nome de exibição único e indicador de ativo |
| `periodos` | Ano/mês único, origem do arquivo e data UTC da importação |
| `posicoes` | Posição positiva, uma linha por município/período e chaves estrangeiras |
| `importacoes_pendentes` | Token, arquivo validado em BLOB, ano/mês e expiração em epoch |

`Municipio` e `Periodo` têm várias `Posicao`. O ranking anterior e a evolução são calculados na consulta, sem colunas derivadas. A evolução é `posição anterior − posição atual` e exige o mês imediatamente anterior, inclusive entre anos. Lacunas geram ausência de comparação. Critérios completos estão no [guia de uso](USO.md).

A interface valida o arquivo e salva uma revisão temporária com token aleatório. O operador confirma usando esse token. A confirmação verifica novamente o conteúdo e os conflitos, grava todas as competências em uma transação e consome a revisão. Substituir um período remove todas as suas posições antes de inserir as novas; falhas fazem rollback. A API oferece validação sem gravação e confirmação direta via parâmetros multipart.

As revisões expiram em 30 minutos e são removidas na próxima validação. Não há tarefa agendada de limpeza. Os dados da planilha original não são importados automaticamente no deploy.

## Inicialização e disponibilidade

O lifespan executa `Base.metadata.create_all(engine)`. Isso cria tabelas ausentes; mudanças em tabelas existentes exigem uma migração escrita e testada pelo desenvolvedor. O SQL em `docs/referencia/03_MODELO_DADOS.sql` é referência, não ferramenta de atualização.

`GET /health` executa `SELECT 1` pela sessão da aplicação: retorna `200 {"status":"ok"}` ou `503` quando o banco está indisponível. A verificação confirma acesso ao banco, mas não testa integridade de todas as tabelas nem inicia o navegador de exportação.

## Relatórios

O serviço gera três páginas HTML com CSS, fontes locais, imagens incorporadas e gráficos SVG. Playwright abre um arquivo temporário no Chromium e produz PDF com texto selecionável ou ZIP com três PNGs. Requisições HTTP/HTTPS são bloqueadas durante a renderização. Um semáforo limita duas exportações simultâneas por processo. Os temporários são removidos após a operação; os relatórios não são persistidos.

O Docker instala o Chromium correspondente à versão de Playwright do lockfile. O processo roda como UID/GID `10001`, com um worker. O Compose fornece memória compartilhada e `init` para gerenciar subprocessos. Para dimensionar, meça consumo com relatórios reais antes de impor limites de CPU/memória.

## Limites atuais

- SQLite é o único banco suportado pela configuração e pelo uso de PRAGMA. Alterar apenas `DATABASE_URL` não implementa suporte a PostgreSQL.
- A implantação documentada usa uma instância, um worker e volume local. Não distribua o mesmo arquivo SQLite entre nós ou réplicas.
- Autenticação, autorização, rate limiting e limite de corpo no proxy precisam ser definidos na infraestrutura; os detalhes estão em [SECURITY.md](../SECURITY.md).
- Não existe sistema de migração de esquema, fila de tarefas ou atualização automática de dados.
- Relatórios registram horário de Fortaleza explicitamente; timestamps de importação usam UTC.
