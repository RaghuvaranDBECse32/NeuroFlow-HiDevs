# Deployment guide

## Current deployment boundary

The local FastAPI app in `backend.main:app` is a single-user SQLite prototype. A Render free-tier URL is listed in the root README, but the repository does not contain fresh health-check output or deployment logs; verify the URL and environment before relying on it. The PostgreSQL/Redis candidate in `backend.production:app` is not production-certified. Do not point it at user data until migrations, authentication isolation, backup/restore, and service health are exercised.

## Local prototype

1. Create a Python virtual environment and install `backend/requirements.txt`.
2. Set `NEUROFLOW_TOKEN` to a random secret. Optionally set `NEUROFLOW_DB` and `CORS_ORIGINS`.
3. Run `uvicorn backend.main:app --host 127.0.0.1 --port 8000` from the repository root.
4. Check `GET /health`, then open `http://127.0.0.1:8000/docs`.

The root `compose.yaml` runs only the SQLite prototype. Keep it bound to localhost unless you add TLS, access controls, and persistent protected storage.

## PostgreSQL/Redis candidate

The production compose file expects `.env` in the repository root and defines PostgreSQL with pgvector, Redis, the API, Next.js dashboard, Nginx, MLflow, and Prometheus. Set `POSTGRES_PASSWORD`, matching `DATABASE_URL`, `NEUROFLOW_TOKEN`, and provider-specific settings as required. Use a URL-encoded database password in `DATABASE_URL`, and keep all secrets out of source control. The metrics scraper receives the bearer token through the Prometheus container environment to create a private token file. Install `backend/requirements.production.txt` in the image. Apply SQL migrations with `python -m backend.db.migrate` only after reviewing the target database and backing it up.

Start only in a disposable development environment with Docker available:

```sh
docker compose --env-file .env -f infra/docker-compose.prod.yml up --build
```

The compose candidate and images have not been validated here. Nginx publishes the web app on localhost port 8080 and routes API paths to FastAPI. MLflow and Prometheus remain private on the Compose network. The API health endpoint checks PostgreSQL and Redis; verify it with `scripts/health_check.py` before testing application routes.

## Hosted deployment checklist

- Provision managed PostgreSQL/pgvector and Redis, private to the application network.
- Configure secrets through the host's secret manager and apply migrations from a reviewed release.
- Set allowed browser origins explicitly; terminate TLS at the host/reverse proxy.
- Enable backups, restore drills, log retention, alerting, and resource limits.
- Deploy a pinned image, check `/health`, run authenticated ingest/query smoke tests with disposable data, and record the deployment revision and observed response.
- No live production deployment or URL is asserted by this guide.
