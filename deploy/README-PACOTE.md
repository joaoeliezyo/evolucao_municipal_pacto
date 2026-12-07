# Pacote de deploy — Pacto pelo Piauí

Este pacote contém o código e os arquivos para construir a imagem Docker e implantar a aplicação em Docker Standalone/Portainer. Não contém imagem Docker pronta, banco de dados, configurações pessoais, testes ou ferramentas de desenvolvimento. O primeiro build precisa de internet.

## Conteúdo

- `app/`: aplicação, templates compartilhados entre site e relatório, scripts, CSS, logo transparente, fontes e licenças locais.
- `requirements.txt` e `requirements.lock`: dependências declaradas e versões exatas usadas na imagem.
- `Dockerfile` e `.dockerignore`: build com Python 3.12, Chromium headless shell, dados de fuso horário e usuário sem privilégios.
- `compose.yaml` e `.env.example`: execução com build no servidor.
- `deploy/portainer-stack.yaml`: Stack para usar uma imagem previamente construída/publicada.
- `MANIFEST.sha256`: checksums dos arquivos do pacote.

## Executar diretamente no servidor

Requer Docker Engine e Docker Compose v2. Extraia o ZIP e entre no diretório `pacto-municipal-deploy`:

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 pacto
curl --fail http://127.0.0.1:8000/health
```

As exportações PDF e PNG usam o visual atual do dashboard e três páginas de 1600 × 1000 px, com todos os dados essenciais visíveis. Não há build de frontend nem download de fontes durante a execução.

Edite `.env` antes de iniciar para alterar porta, endereço de bind ou nome do volume. O padrão publica somente em `127.0.0.1:8000`. Para acessar pela rede interna, configure `PACTO_BIND_ADDRESS` com o IP privado do servidor. Dashboard: `/dashboard`; importação: `/imports`; documentação da API: `/docs`.

## Implantar pelo Portainer

1. Em uma máquina com Docker, construa a imagem a partir da raiz extraída, usando o endereço do seu registry e uma tag de versão:

   ```bash
   docker build -t registry.exemplo.com/equipe/pacto-municipal:1.0.0 .
   docker login registry.exemplo.com
   docker push registry.exemplo.com/equipe/pacto-municipal:1.0.0
   ```

2. No Portainer, cadastre as credenciais em **Registries** se o registry for privado.
3. Selecione o ambiente Docker Standalone e abra **Stacks → Add stack → Web editor**.
4. Cole o conteúdo de `deploy/portainer-stack.yaml`.
5. Cadastre `PACTO_IMAGE=registry.exemplo.com/equipe/pacto-municipal:1.0.0`. Opcionalmente configure `PACTO_PORT` (padrão `8000`), `PACTO_BIND_ADDRESS` (padrão `127.0.0.1`) e `PACTO_VOLUME_NAME` (padrão `pacto-data`).
6. Implante a Stack e verifique logs e saúde. Teste importação e exportações PDF/PNG. A parada normal aguarda até 60 segundos para concluir requisições em andamento.

O ZIP é o contexto de construção; não deve ser enviado como arquivo de Stack. O Web editor usa somente o YAML e precisa da imagem disponível no registry ou previamente carregada no host Docker selecionado. Construa a imagem para a arquitetura desse host. A configuração fornecida não é uma Stack Swarm.

## Dados e acesso

O SQLite fica em `/app/data/app.db`, persistido no volume `pacto-data`. A instalação começa vazia. Não remova o volume nem use `docker compose down -v` para atualizar. Mantenha uma instância, um worker e armazenamento local ao host. Um bind mount alternativo deve permitir escrita ao UID/GID `10001`.

A aplicação não possui autenticação. Configure acesso restrito, HTTPS e autenticação no proxy para as rotas de importação antes de disponibilizá-la externamente. Publique em domínio raiz ou subdomínio dedicado. Se o proxy roda em container, conecte-o à mesma rede Docker e use `http://pacto:8000`: o endereço `127.0.0.1` do proxy não aponta para a aplicação.

## Backup e atualização

Com os comandos Compose executados na raiz extraída, faça backup em um diretório novo, com breve parada para copiar o SQLite consistentemente:

```bash
mkdir -p backups
docker compose stop pacto
docker compose cp pacto:/app/data/. ./backups/
docker compose start pacto
```

Guarde a cópia em outro armazenamento, com data de identificação e acesso restrito. Para restaurar, use um volume novo/vazio e uma imagem compatível com o esquema do banco. Crie o container uma vez, pare-o, copie os arquivos e ajuste a propriedade:

```bash
docker compose stop pacto
docker compose cp --archive ./backups/. pacto:/app/data/
docker compose run --rm --no-deps --user 0 pacto chown -R 10001:10001 /app/data
docker compose start pacto
```

No Portainer, as ações equivalentes são parar/iniciar o container e copiar o diretório com `docker cp` usando seu nome real. Para atualizar, faça backup, publique uma nova tag e altere `PACTO_IMAGE` na Stack, mantendo o volume. O retorno à tag anterior exige também restaurar um backup compatível se o esquema tiver mudado. A aplicação cria tabelas ausentes, mas não migra tabelas existentes automaticamente.
