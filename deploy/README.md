# Linux deployment bundle

This repository contains the production-built static frontend and the runtime FastAPI application. Each release is tagged with a sequential Semantic Version (`vMAJOR.MINOR.PATCH`).

## Requirements

- Linux server with Docker Engine and Docker Compose plugin.
- Public DNS `A`/`AAAA` records for `example.com`, `admin.example.com`, and `api.example.com` pointing to the server.
- Inbound TCP ports 80 and 443 available. Caddy obtains and renews HTTPS certificates automatically.

## Configure and start

```sh
cp .env.example .env
chmod 600 .env
```

Edit `.env`: set `DOMAIN`, a unique admin username, and a cryptographically random `SECRET_KEY` with at least 32 characters. Generate `POSTGRES_PASSWORD` as URL-safe hex (for example, `openssl rand -hex 32`) because Compose uses it in the database connection URL. Set a random `ADMIN_PASSWORD` with at least 16 characters. Do not commit `.env`.

```sh
docker compose up -d --build
docker compose ps
docker compose logs -f
```

The public website is served at `https://$DOMAIN`; every `/admin` URL on the main domain redirects to `https://admin.$DOMAIN`, which serves the admin dashboard. The API and health endpoint are served at `https://api.$DOMAIN` and `https://api.$DOMAIN/api/health`. The browser derives the API hostname from either the main or admin hostname. Direct backend and database ports are not exposed publicly. PostgreSQL, Caddy certificates, and uploaded files use persistent Docker volumes.

## Release updates

Build a release from the source repository with `./build-deployment.ps1`. This creates and commits the next patch version and an annotated `vX.Y.Z` tag in the separate `deployment/` Git repository. Use `-Bump minor` or `-Bump major` for planned breaking/API or feature milestones. Configure a separate remote for `deployment/`, then push the commit and tag. On the server:

```sh
git pull --ff-only
docker compose up -d --build
```

Back up the PostgreSQL volume and uploads volume before upgrading. Keep deploy releases in order; do not skip directly between unreviewed schema changes.
