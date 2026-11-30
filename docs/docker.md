# Docker — Revista Express

O `docker-compose.yml` da raiz sobe dois serviços: `db` (PostgreSQL 17) e `app` (Django, porta 8000, por padrão só em `127.0.0.1`; ver [Abrir na rede](#abrir-na-rede)). Mongo, API e editor React saíram do compose (D-187). Variáveis: `app/.env.example`; o compose lê o `.env` da **raiz**, e todas têm default de desenvolvimento.

## Subir

```bash
docker compose up -d --wait db
docker compose run --rm app python manage.py migrate
docker compose run --rm app python manage.py createsuperuser
docker compose up -d app
```

O `app` abre em `http://localhost:8000/` (leva ao Painel do ano mais novo; sem ano, a `/ui/anos/`). O `CMD` da imagem já roda `migrate` antes do servidor (`app/Dockerfile`).

Produção usa outro compose: ver [Produção](#produção). Nunca faça commit do `.env`.

## Produção

Guia completo para a Infra (Portainer, proxy, backup, problemas comuns): [`INFRA.md`](../INFRA.md).

`docker-compose.prod.yml` (D-214): Gunicorn (3 workers, timeout 120 s) no lugar do `runserver`, `DEBUG` desligado, código dentro da imagem, mídia no volume `media`, `restart: unless-stopped`. Ao subir, roda `migrate` e `collectstatic`.

```bash
cp .env.prod.example .env      # preencher: POSTGRES_PASSWORD, DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS
docker compose -f docker-compose.prod.yml up --build -d
docker compose -f docker-compose.prod.yml exec app python manage.py createsuperuser
```

- O app escuta só em `127.0.0.1:${APP_PORT:-8000}`; o proxy reverso do servidor (Nginx/Traefik) faz o HTTPS e repassa para lá, com limite de upload de 50 MB.
- Os estáticos saem do próprio Django (`sistema/urls.py`, só sem DEBUG); a mídia sai pelas views com permissão, nunca direto do proxy.
- Backup: volume `pg-dados` (use o `pg_dump` abaixo, com `-f docker-compose.prod.yml`) e volume `media`.
- Testar no próprio PC sem mexer no dev: `docker compose -p revista-prod-teste --env-file <arquivo> -f docker-compose.prod.yml up --build -d` com `APP_PORT` livre; `down -v` no fim.

## Dia a dia

| Quero… | Comando |
|---|---|
| ver os logs | `docker compose logs -f app` |
| rodar os testes | `docker compose run --rm app python manage.py test` |
| abrir um shell Django | `docker compose run --rm app python manage.py shell` |
| parar | `docker compose down` |
| parar e **apagar o banco** | `docker compose down -v` |

Cada worktree usa o próprio banco com `docker compose -p <nome> …` (o compose não fixa `container_name` nem expõe a porta do Postgres). Se o `.env` da raiz fixa `COMPOSE_PROJECT_NAME`, defina também `COMPOSE_PROJECT_NAME=<nome>` no ambiente do comando, senão a stack sobe em cima do dev. Suíte E2E numa stack isolada: [`e2e.md`](e2e.md#stack-isolada).

## Abrir na rede

Por padrão o `app` escuta só em `127.0.0.1`. Para acessar o dev de outro computador da rede (D-209):

```bash
APP_BIND=0.0.0.0 DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,<ip da máquina> docker compose up -d app
```

A porta publicada é `${APP_BIND:-127.0.0.1}:${APP_PORT:-8000}`. Sem `APP_BIND`, volta a ficar fechada: abrir é escolha a cada subida, porque o dev roda com DEBUG. O compose de produção não lê `APP_BIND` (sempre `127.0.0.1`).

## PostgreSQL: backup e restore

```bash
# backup
docker compose exec db pg_dump -U revista revista > backup-$(date +%F).sql

# restore (num banco vazio)
docker compose exec -T db psql -U revista revista < backup-AAAA-MM-DD.sql
```

## Levar os dados de uma máquina para outra (D-320)

O `pg_dump` leva os usuários junto, quebra ids de usuário entre máquinas e não leva `app/media/` (capas, itens, infográficos, PDFs de atividades). Para portar, use os três comandos; eles nunca tocam em usuários, grupos e senhas (as FKs de usuário viajam como `username`):

```bash
# máquina A: gera o .zip (dados do nucleo + media/), sem usuários
docker compose run --rm app python manage.py exportar_banco /app/backup.zip     # cai em app/backup.zip

# máquina B: os usuários precisam existir (criar_usuarios); depois esvazia e preenche
docker compose run --rm app python manage.py limpar_banco --confirmar           # apaga nucleo + media/
docker compose run --rm app python manage.py preencher_banco /app/backup.zip

# alternativa sem arquivo: carga dos seeds do repositório (cadastros, templates, infográficos; matriz só com --pdfs)
docker compose run --rm -v "$PWD/docs/fontes/2025/PDFs Matriz Comunitária:/pdfs:ro" app \
  python manage.py preencher_banco --seeds --ano 2026 --usuario <username> --pdfs /pdfs
```

- `preencher_banco` recusa banco com dados (rode `limpar_banco`), zip de outra migração (rode `migrate`) e usuário ausente (nada é gravado).
- `limpar_banco` apaga também `app/media/`. `Bloqueio` (expira em 30 s) não entra na exportação.
- `--seeds` não leva o que foi criado à mão (projetos, cortes, revistas, validações, capas): para isso, use o .zip.

## Troubleshooting

- **Porta 8000 já em uso:** `APP_PORT=8002 docker compose up -d app`, ou outro nome de projeto com `-p`.
- **`app` não sobe:** `docker compose logs app`. Sem `DJANGO_DEBUG=1`, a `DJANGO_SECRET_KEY` é obrigatória.
- **Tela quebrada depois de trocar de branch:** falta aplicar migração. `docker compose run --rm app python manage.py migrate`.
- **Banco não conecta:** `docker compose ps` deve mostrar `db` como `healthy`.
