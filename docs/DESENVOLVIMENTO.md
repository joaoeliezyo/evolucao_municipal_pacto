# Desenvolvimento

## Ambiente local

Requer Python 3.12+, `venv` e navegador Chromium para relatórios. Na raiz:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock -r requirements-dev.txt
python -m playwright install --with-deps --only-shell chromium
python -m uvicorn app.main:app --reload
```

No Windows, ative com `.venv\Scripts\Activate.ps1`. A instalação de dependências de sistema do Playwright pode exigir privilégios administrativos no Linux. Um Chrome/Chromium já instalado também pode ser indicado por `EXPORT_BROWSER_PATH`.

O banco padrão é `data/app.db`. Para trabalhar sem usar dados existentes:

```bash
DATABASE_URL=sqlite:////tmp/pacto-dev.db python -m uvicorn app.main:app --reload
```

O diretório pai de uma URL SQLite personalizada deve existir e permitir escrita. `.env` serve à interpolação do Docker Compose: a execução direta de Python não lê esse arquivo automaticamente.

## Testes

```bash
python -m pytest -q
```

| Arquivo | Cobertura |
| --- | --- |
| `test_imports.py` | Excel, transação, substituição, confirmação, expiração e API |
| `test_ranking.py` | Evolução, empates, filtros, lacunas, virada do ano e navegação |
| `test_exports.py` | PDF pesquisável, três páginas, ZIP/PNG, filtros e falhas do navegador |
| `test_security.py` | ZIP/XML malicioso, limites, overflow e cabeçalhos HTTP |
| `test_health.py` | Conexão do healthcheck e resposta de indisponibilidade |
| `test_semantics.py` | Estrutura HTML, identificadores, cabeçalhos e alternativas acessíveis dos gráficos |

Os testes usam bancos temporários, com sessões HTTP redirecionadas por monkeypatch. Não dependem de dados locais. `examples/COLOCAÇÃO PACTO.xlsx` é a fixture com os registros mensais de exemplo; mantenha-a versionada. Os cenários de aceitação de setembro limitam explicitamente os dados a esse período. Os testes de exportação iniciam processos Chromium reais. Para uma execução parcial sem exportações: `python -m pytest -q --ignore=tests/test_exports.py`.

## Dependências

`requirements.txt` descreve as faixas das bibliotecas de execução. `requirements-dev.txt` acrescenta somente ferramentas de teste. `requirements.lock` fixa as dependências diretas e transitivas de execução e é a entrada do Dockerfile. O lock inicial foi extraído do ambiente Python 3.13/Linux usado no projeto, sem ferramentas de auditoria/teste; o build e a execução da imagem foram verificados em Python 3.12.

Para atualizar o lock, use um ambiente limpo, antes de instalar ferramentas de desenvolvimento:

```bash
python3 -m venv /tmp/pacto-lock
/tmp/pacto-lock/bin/python -m pip install -r requirements.txt
/tmp/pacto-lock/bin/python -m pip freeze > requirements.lock
```

Use um diretório novo caso `/tmp/pacto-lock` já exista. Revise as mudanças, reinstale o ambiente de desenvolvimento com o novo lock, reinstale o Chromium e execute a suíte completa. O lock fixa versões Python; a imagem base Debian/Python ainda recebe atualizações e não está fixada por digest. Valide a arquitetura de destino ao construir cada release.

## Como evoluir o código

1. Localize a regra no módulo indicado em [Arquitetura](ARQUITETURA.md).
2. Altere o serviço e seus consumidores. Ao mudar contratos HTTP, ajuste schemas/templates/scripts e o guia de uso.
3. Se mudar o esquema, prepare uma migração explícita e teste com uma cópia do banco atual. Faça backup antes de aplicar.
4. Execute os testes pertinentes e a suíte completa quando houver mudanças de fluxo, persistência ou exportação.
5. Construa a imagem e valide dashboard, importação, exportações e reinício com persistência antes da publicação.

As URLs `/assets/*.svg` foram mantidas após a mudança física para `app/static/assets/`. Alterações de caminhos devem considerar `main.py`, `export_service.py`, templates e scripts.

## Release

Use tags de imagem identificáveis, como uma versão ou hash do commit. Registre a tag anterior, faça backup e siga o procedimento de [atualização](IMPLANTACAO.md). Documentos em `docs/referencia/` preservam requisitos e registros antigos; não são dependências de execução nem instruções operacionais atuais.

## Validação da preparação para Docker

Em 17/11/2026, a suíte local em Python 3.13/Linux passou com **39 testes**, incluindo os relatórios reais. Houve um aviso de depreciação de Starlette/TestClient com httpx, sem falhas. A imagem foi construída em Python 3.12/Linux amd64 e validada por HTTP: healthcheck, páginas, recursos estáticos, importação de 108 registros, PDF pesquisável com três páginas e ZIP com três PNGs de 1600 × 1000. A recriação do container preservou os registros no volume separado de teste. O processo foi verificado com UID `10001`, e testes, documentos e exemplos estavam ausentes da imagem.

### Validação da configuração atual

Em 07/12/2026, o build atualizado passou em Python 3.12/Linux amd64, com as versões do lockfile, Chromium headless shell e `tzdata`. Um container Compose isolado, com porta e volume próprios, foi validado por HTTP: healthcheck saudável, dashboard, importação, CSS, fontes, logo transparente, importação dos 132 registros da planilha atual, PDF pesquisável de três páginas e ZIP com três PNGs de 1600 × 1000. A recriação preservou os registros no volume de teste. O processo executou com UID/GID `10001`; testes, documentos, exemplos, `.env` e metadados Git ficaram fora da imagem. Os recursos temporários dessa validação foram removidos.

Essa validação foi local; não inclui implantação no Portainer de destino nem configuração do seu proxy ou registry.
