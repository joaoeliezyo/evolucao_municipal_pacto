# Estado do projeto e continuidade

Atualizado em 02/10/2026.

> Registro histórico. O estado atual e as alterações ainda não publicadas estão no [CHANGELOG](../../CHANGELOG.md); consulte também o [README](../../README.md). As referências a commits, testes e pendências abaixo descrevem aquela entrega.

## Entrega atual

Dashboard funcional com importação Excel em duas etapas, confirmação de
substituição, histórico em SQLite, filtros automáticos, ranking por evolução,
medalhas, nove KPIs e gráficos Chart.js reais.

O dashboard usa a identidade JUCEPI, largura máxima de 1600 px e três gráficos
individuais por linha em desktop. Os KPIs não têm ícones; as linhas dos gráficos
individuais usam o azul do rodapé (`#1e40af`). O rodapé reproduz textos, links,
ícones e créditos do site de referência e permanece na base da página.

A exportação usa o desenho original de `assets/export.svg`, sem recoloração.
O ícone foi ampliado duas vezes e elevado 50 px; o menu compacto contém somente
PNG e PDF. Exportações seguem os filtros atuais e contêm três páginas 16:10.
PNG baixa ZIP; PDF contém texto pesquisável. O aviso de download iniciado
desaparece após cinco segundos.

## Git

Repositório: https://github.com/joaoeliezyo/evolucao_municipal_pacto
Branch: `main`.
Commit da implementação: `b612ae5`.

O envio desse commit falhou por falta de credenciais HTTPS:
`could not read Username for 'https://github.com'`.
Após configurar a autenticação, conferir os commits locais e executar:

```bash
git status
git log -3 --oneline
git push origin main
```

A atualização de encerramento está em um commit de documentação posterior
ao commit da implementação; consulte `git log -3 --oneline` para identificá-lo. Arquivos de instruções e configurações de IA
são ignorados, incluindo `05_PROMPT_CODEX.md`, `.agents/` e `.codex/`.
Este documento registra o estado funcional do projeto, sem instruções de IA.

## Executar

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Dashboard: http://127.0.0.1:8000/dashboard
Importação: http://127.0.0.1:8000/imports
API: http://127.0.0.1:8000/docs

O banco `data/app.db` é criado automaticamente e não é versionado.
Em uma instalação nova, importar `COLOCAÇÃO PACTO.xlsx` informando o ano correto.
Como referência de teste, o ano 2026 produz 108 posições de janeiro a setembro.

A exportação requer Chrome/Chromium. Se não houver navegador instalado:

```bash
python -m playwright install chromium
```

Também é possível configurar `EXPORT_BROWSER_PATH` com o executável instalado.
`DATABASE_URL` permite escolher outro arquivo SQLite.

## Validação

Última execução completa: 32 testes passaram, com um aviso de depreciação da
integração Starlette/httpx. O aviso não impediu os testes.

```bash
python -m pytest -q
```

Os testes cobrem importação, confirmação, substituição, rollback, evolução,
filtros e exportações. Os testes de exportação precisam iniciar o navegador.
O SQL documentado foi validado em banco temporário: quatro tabelas equivalentes
aos modelos, execução idempotente e restrições de integridade. Não executar no
banco de trabalho para tentar migrar o esquema.

## Pendências

1. Configurar autenticação e enviar os commits ao GitHub.
2. Publicar a aplicação em um ambiente definitivo, com SQLite persistente e
   navegador disponível para exportação.
3. Homologar a importação e confirmar o redirecionamento ao dashboard.
4. Conferir filtros, gráficos e downloads PNG/PDF no ambiente publicado.

Aliases configuráveis de nomes foram sugeridos para uma etapa futura.
Não são necessários para a planilha atual. Não há sistema de migrações;
`create_all` cria tabelas ausentes, mas não atualiza tabelas existentes.

## Referências

- `README.md`: instalação, operação e recursos.
- `01_PRD.md`: objetivo, municípios e critérios de aceite originais.
- `02_ARQUITETURA.md`: estrutura e fluxos implementados.
- `03_MODELO_DADOS.sql`: esquema equivalente aos modelos SQLAlchemy.
- `04_CONTRATO_EXCEL.md`: contrato da planilha.
- `06_CHECKLIST_TESTES.md`: verificações concluídas e pendências.
- `07_UI_SPEC.md`: decisões visuais atuais.
