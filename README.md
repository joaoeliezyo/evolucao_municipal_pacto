# Dashboard Pacto pelo Piauí

Aplicação da JUCEPI para importar posições mensais de 12 municípios, acompanhar o ranking de agilidade e exportar relatórios PDF e PNG com o visual do dashboard.

## Funcionalidades

- Importação de Excel `.xlsx`, com validação e revisão antes da confirmação.
- Filtros de ano, mês e município; tabela de posições e indicadores consolidados.
- Evolução mensal e acumulada no ano, com barras proporcionais para ganhos e perdas.
- Históricos individuais com gráficos interativos e dados acessíveis a leitores de tela.
- Exportação com fontes, cores, componentes e logo transparente do site: PDF pesquisável de três páginas ou ZIP com três imagens PNG de **1600 × 1000 px**. Os dados essenciais ficam escritos no relatório, sem depender de tooltips.

A evolução mensal compara a posição com a do mês anterior, inclusive entre anos. A acumulada usa `primeira posição disponível no ano − posição no mês selecionado`; com menos de dois registros válidos, aparece **Sem comparação**.

## Executar com Docker

Requer Docker Engine e Docker Compose v2 ou posterior. Na primeira execução, na raiz do repositório:

```bash
cp .env.example .env
docker compose config --quiet
docker compose up -d --build
docker compose ps
curl --fail http://127.0.0.1:8000/health
```

Acesse o [dashboard](http://127.0.0.1:8000/dashboard), a [importação](http://127.0.0.1:8000/imports) ou a [documentação da API](http://127.0.0.1:8000/docs). O banco começa vazio. Importe uma planilha e informe o ano de referência; o ano não é deduzido do arquivo Excel.

O primeiro build precisa de internet para baixar a imagem Python, os pacotes e o Chromium headless. Na execução, o dashboard e os relatórios usam CSS, JavaScript, fontes e imagens locais. Não é necessário instalar Node.js ou executar um build do Tailwind.

### Configuração

Edite `.env` conforme a instalação:

| Variável | Padrão | Uso |
| --- | --- | --- |
| `PACTO_IMAGE` | `pacto-municipal:local` | Nome/tag da imagem local ou publicada |
| `PACTO_BIND_ADDRESS` | `127.0.0.1` | Interface do host em que a porta será publicada |
| `PACTO_PORT` | `8000` | Porta no host; altere se estiver ocupada |
| `PACTO_VOLUME_NAME` | `pacto-data` | Nome estável do volume SQLite |

O banco fica em `/app/data/app.db`, no volume nomeado. Mantenha `PACTO_VOLUME_NAME` ao atualizar a mesma instalação. Instalações independentes devem usar nomes de volume e portas diferentes.

O container executa como usuário `pacto` (UID/GID `10001`), com um worker e sem reload. O Chromium e suas dependências são instalados durante o build. Os relatórios identificam a cidade como **Teresina**; o identificador IANA de fuso usado é `America/Fortaleza`, compatível com o horário da cidade.

### Operação

```bash
docker compose logs --tail=100 pacto
docker compose stop pacto
docker compose start pacto
```

Após atualizar o código, reconstrua e recrie o serviço mantendo o volume:

```bash
docker compose up -d --build
```

O healthcheck verifica HTTP e acesso ao banco. Para conferir o navegador de exportação, gere um PDF e um PNG pelo dashboard. O período de parada de 60 segundos permite finalizar requisições em andamento.

Para backup, restauração, publicação de imagem e implantação no Portainer, siga [Implantação](docs/IMPLANTACAO.md). O arquivo [`deploy/portainer-stack.yaml`](deploy/portainer-stack.yaml) usa uma imagem já publicada e não faz build no Web editor.

## Executar sem Docker

Requer Python 3.12 ou posterior e um ambiente virtual. Na raiz do projeto:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock -r requirements-dev.txt
python -m playwright install --with-deps --only-shell chromium
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

No Windows, ative o ambiente com `.venv\Scripts\Activate.ps1`. A instalação das dependências de sistema do navegador pode exigir privilégios administrativos no Linux. Um Chrome/Chromium instalado pode ser indicado por `EXPORT_BROWSER_PATH`.

O banco local padrão é `data/app.db`. A execução direta de Python não carrega `.env` automaticamente; defina `DATABASE_URL` no ambiente se precisar de outro banco SQLite. Consulte [Desenvolvimento](docs/DESENVOLVIMENTO.md).

## Testes

```bash
python -m pytest -q
```

A suíte cobre importação, segurança, ranking, filtros, semântica/acessibilidade do HTML, healthcheck e exportações PDF/PNG. Os testes usam bancos temporários e a planilha em `examples/`; os de exportação exigem Chromium disponível.

## Estrutura e versionamento

| Caminho | Responsabilidade | Entra na imagem? |
| --- | --- | --- |
| `app/` | Backend, templates, CSS, JavaScript, fontes/licenças e logos | Sim |
| `app/templates/partials/` | Componentes compartilhados entre dashboard e relatório | Sim |
| `app/static/reference.css` | Tailwind já compilado a partir da referência visual | Sim |
| `app/static/ui.css`, `app/static/report.css` | Ajustes da interface e diagramação de exportação | Sim |
| `requirements.lock` | Versões exatas das dependências de execução | Sim |
| `requirements.txt`, `requirements-dev.txt` | Faixas de dependências e ferramentas de teste | Não |
| `Dockerfile`, `.dockerignore` | Construção da imagem e seleção do contexto | Usados no build |
| `compose.yaml`, `.env.example`, `deploy/` | Configuração e instruções de implantação | Não |
| `tests/`, `examples/` | Testes e planilha de exemplo | Não |
| `docs/`, `novo_design.html`, `logo independente.svg` | Documentação e referências originais de design | Não |
| `data/`, `backups/`, `dist/`, `output/` | Dados e artefatos locais, ignorados pelo Git | Não |

Versione os templates, os CSS locais, as fontes com suas licenças, os assets em `app/static/`, os testes, a planilha de exemplo e o lockfile. A logo usada pela aplicação está em `app/static/brand/logo independente.svg`, com fundo transparente. A rota `/assets` serve os SVGs de `app/static/assets/`.

O `.gitignore` exclui dados locais, credenciais, caches, logs, travas de planilhas e artefatos gerados. Código, testes, documentação operacional, referências de design e dependências fixadas permanecem disponíveis para versionamento. Instruções e históricos locais de ferramentas de IA, incluindo o prompt antigo de implementação, ficam excluídos.

O `.dockerignore` permite apenas `app/`, o Dockerfile e o lockfile, excluindo também arquivos temporários, bancos e configurações locais dentro da aplicação. A imagem não leva o banco de desenvolvimento nem as referências de design da raiz.

## Documentação

- [Histórico de mudanças](CHANGELOG.md).

- [Uso, regras de cálculo e API](docs/USO.md).
- [Arquitetura e modelo de dados](docs/ARQUITETURA.md).
- [Desenvolvimento e manutenção](docs/DESENVOLVIMENTO.md).
- [Docker, Portainer, persistência e atualização](docs/IMPLANTACAO.md).
- [Segurança e limitações conhecidas](SECURITY.md).

A aplicação não possui autenticação. A configuração padrão publica somente em localhost; mantenha o acesso restrito e proteja as rotas de importação no proxy antes de disponibilizá-la externamente. A configuração fornecida considera Docker Standalone, uma instância e armazenamento SQLite local.
