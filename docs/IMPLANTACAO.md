# Docker, Portainer e operação

## Escopo

Os arquivos fornecidos atendem Docker Standalone com Compose v2 e uma instância da aplicação. Em Swarm, prepare uma Stack específica, mantenha uma réplica e fixe o serviço ao nó que possui o volume SQLite. O arquivo fornecido não configura placement, rede overlay nem armazenamento distribuído.

O Dockerfile usa Python 3.12/Debian, instala as versões de `requirements.lock` e baixa somente o Chromium headless shell correspondente ao Playwright. Também instala `tzdata`, necessário ao fuso dos relatórios. As fontes, os CSS, as logos e os componentes compartilhados do site/relatório ficam em `app/` e entram na imagem sem depender de CDN ou Node.js. O processo roda como usuário `pacto` (UID/GID `10001`), porta interna `8000`, sem reload e com um worker. Só `app/` e o lockfile são copiados; o contexto de build também exclui dados e arquivos de desenvolvimento.

## Validar localmente

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 pacto
curl --fail http://127.0.0.1:8000/health
```

O primeiro build precisa de internet para baixar a imagem base, pacotes Python, dependências Debian e navegador. A aplicação não precisa baixar recursos da interface ou das exportações ao iniciar. O PDF pesquisável e o ZIP com três PNGs usam o design atual do dashboard. Confirme dashboard, importação e uma exportação em cada formato. O healthcheck testa HTTP e acesso ao banco, não o Chromium. O serviço recebe até 60 segundos para concluir requisições durante uma parada normal. Docker não reinicia automaticamente um processo que esteja apenas `unhealthy`; monitore esse estado no Portainer.

## Construir e publicar a imagem

Substitua o endereço abaixo pelo seu registry e namespace. O registry precisa ser acessível pelo host gerenciado pelo Portainer.

```bash
docker build -t registry.exemplo.com/equipe/pacto-municipal:1.0.0 .
docker login registry.exemplo.com
docker push registry.exemplo.com/equipe/pacto-municipal:1.0.0
```

Construa para a arquitetura do servidor. Se ela for diferente da máquina de build, use Buildx com `--platform linux/amd64` ou `linux/arm64`, conforme o destino, e valide nessa plataforma. O procedimento local não certifica arquiteturas adicionais.

## Criar a Stack no Portainer

1. Se o registry for privado, cadastre suas credenciais em **Registries**.
2. Selecione o ambiente Docker Standalone, abra **Stacks → Add stack** e informe um nome, por exemplo `pacto`.
3. No **Web editor**, cole o conteúdo de `deploy/portainer-stack.yaml`.
4. Cadastre as variáveis abaixo na seção **Environment variables**.
5. Clique em **Deploy the stack**. Acompanhe os logs e o healthcheck do container até ficar saudável.
6. Teste o acesso pelo endereço configurado e valide importação/exportação.

| Variável da Stack | Exemplo | Finalidade |
| --- | --- | --- |
| `PACTO_IMAGE` | `registry.exemplo.com/equipe/pacto-municipal:1.0.0` | Obrigatória: imagem já publicada |
| `PACTO_BIND_ADDRESS` | `127.0.0.1` | Endereço do host para publicar a porta |
| `PACTO_PORT` | `8000` | Porta no host |
| `PACTO_VOLUME_NAME` | `pacto-data` | Nome estável do volume; use um nome diferente por instalação |

O Web editor usa a imagem pronta e não precisa do código-fonte. Não cole o `compose.yaml` local nesse fluxo: ele contém `build` e precisa do contexto do repositório. Não é preciso enviar `.env`; o Portainer interpola as variáveis cadastradas no formulário.

Com o endereço padrão `127.0.0.1`, só o próprio host alcança a porta publicada. Para testar na rede interna, informe o IP privado da interface do servidor em `PACTO_BIND_ADDRESS` e acesse `http://IP_PRIVADO:PORTA/dashboard`. Use `0.0.0.0` apenas quando quiser publicar em todas as interfaces e tiver regras de rede adequadas.

## Proxy e acesso

Se o proxy roda no host, ele pode encaminhar para `http://127.0.0.1:8000`. Se roda em outro container, `127.0.0.1` aponta para o próprio proxy: conecte ambos a uma rede Docker compartilhada, configure upstream `http://pacto:8000` e remova `ports` se o acesso for exclusivamente pelo proxy. Crie a rede externa antes e declare-a nos dois serviços. Essa adaptação depende da sua infraestrutura.

Publique no domínio raiz ou em um subdomínio dedicado: os templates usam caminhos absolutos como `/static`, `/assets` e `/dashboard`. A implantação sob um prefixo de URL não está configurada. Para encaminhar cabeçalhos de proxy, configure `--forwarded-allow-ips` no comando Uvicorn com os IPs confiáveis da sua rede.

O sistema não possui usuários nem autenticação. Antes de oferecer acesso externo, configure HTTPS, autenticação no proxy, limite de corpo HTTP um pouco acima de 10 MB para acomodar o multipart e limites de requisições. Proteja `/imports` e suas subrotas e `/api/imports`; o token da revisão não autentica o operador. Consulte [SECURITY.md](../SECURITY.md).

## Banco e persistência

O banco fica em `/app/data/app.db`. O volume nomeado preserva os dados quando o container é recriado ou atualizado. O Compose usa nome explícito, independente do nome da Stack. Não execute `docker compose down -v` nem remova o volume no Portainer se quiser preservar os dados.

Uma instalação nova cria tabelas vazias. A imagem não leva o `data/app.db` da máquina de desenvolvimento. Use armazenamento local ao host; não compartilhe o arquivo SQLite entre servidores. Se trocar o volume por bind mount, crie o diretório e ajuste a propriedade para UID/GID `10001` antes de iniciar o serviço. Não altere o usuário do container para root como correção de permissões.

Variáveis da aplicação:

| Variável | Padrão na imagem | Observação |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:////app/data/app.db` | Só SQLite é suportado; mantenha o arquivo dentro do volume |
| `EXPORT_BROWSER_PATH` | Não definida | O Playwright usa o Chromium incluído; só defina para um executável existente no container |
| `PLAYWRIGHT_BROWSERS_PATH` | `/opt/playwright` | Definida no Dockerfile; não sobrescreva sem instalar navegador no novo caminho |

## Backup, migração do banco local e restauração

O exemplo abaixo usa Compose no host com repositório presente. No Portainer, substitua os comandos Compose por **Stop/Start** e use o ID/nome real do container em `docker cp`. Arquivos copiados por `docker cp` ficam na máquina onde o comando é executado. O backup inclui todo o SQLite, inclusive revisões pendentes que ainda estejam armazenadas.

Para criar uma cópia consistente com breve indisponibilidade:

```bash
mkdir -p backups
docker compose stop pacto
docker compose cp pacto:/app/data/. ./backups/
docker compose start pacto
```

Copie todo o diretório com o serviço parado para incluir eventuais arquivos auxiliares do SQLite. Guarde o backup em outro armazenamento com acesso restrito e data de identificação. O exemplo usa uma pasta vazia por backup; não misture backups diferentes no mesmo diretório.

Para migrar o banco de desenvolvimento, pare o Uvicorn local antes de copiar `data/`. Para restaurar, use uma instalação com volume novo/vazio e a imagem compatível com o esquema do backup. Crie/inicie a instalação uma vez para preparar o volume e então pare o serviço:

```bash
docker compose stop pacto
docker compose cp --archive ./backups/. pacto:/app/data/
docker compose run --rm --no-deps --user 0 pacto chown -R 10001:10001 /app/data
docker compose start pacto
```

Para migrar os dados locais, substitua `./backups/.` por `./data/.`. Não restaure por cima de um diretório com arquivos SQLite de outra execução: use um volume novo para evitar arquivos auxiliares antigos. O passo como root ajusta somente a propriedade dos dados. No Portainer, um container auxiliar temporário com o mesmo volume pode fazer essa correção. Depois verifique `/health`, períodos do dashboard e uma exportação. Teste restauração periodicamente.

## Atualização e rollback

1. Execute testes, construa a nova imagem e publique com uma tag nova.
2. Registre a tag anterior e faça backup consistente do banco.
3. No editor da Stack, altere `PACTO_IMAGE` e atualize a Stack, mantendo `PACTO_VOLUME_NAME`.
4. Verifique logs, saúde, dados e exportações.

Em caso de falha sem alteração de esquema, volte à tag anterior e atualize a Stack. Se houve migração de banco incompatível, restaure também o backup compatível em um volume novo. `create_all` não migra tabelas existentes; uma release que altera o esquema deve fornecer e testar sua migração antes do deploy.

## Diagnóstico

| Sintoma | Verificação |
| --- | --- |
| `permission denied` / `unable to open database` | Caminho, volume e permissão de escrita do UID `10001` |
| `address already in use` | Troque `PACTO_PORT` ou libere a porta no host |
| Exportação retorna 503 | Logs, espaço em `/tmp`, memória e executável de navegador configurado |
| Container saudável, acesso remoto falha | Endereço de bind, firewall, proxy e porta publicada |
| Dados desaparecem após deploy | Nome do volume e URL SQLite; imagem nova não inclui dados locais |
| Stack não encontra imagem | Tag publicada, credenciais do registry e arquitetura |

A rotação dos logs usa três arquivos de até 10 MB por container. O volume SQLite precisa de monitoramento e backup próprios. `shm_size: 256mb` destina memória compartilhada ao Chromium; não limita a memória total do container.

## Referências oficiais

- [Stacks no Portainer](https://docs.portainer.io/user/docker/stacks/add).
- [Docker Compose e volumes](https://docs.docker.com/compose/gettingstarted/).
- [Instalação dos navegadores Playwright](https://playwright.dev/python/docs/browsers).
- [Playwright em Docker](https://playwright.dev/python/docs/docker).
