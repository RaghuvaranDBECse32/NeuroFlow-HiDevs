# API reference

The FastAPI prototype exposes an OpenAPI document at `/openapi.json` and interactive Swagger UI at `/docs` while running. `docs/api-contracts.md` describes the intended broader product contract; it is not proof that every described endpoint exists in the current app.

## Prototype routes

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/health` | None | Liveness response with request ID |
| `GET` | `/metrics` | Bearer token | Prometheus-style request counters and latency |
| `POST` | `/ingest` | Bearer token | Multipart upload for supported text/document formats, subject to size limit |
| `POST` | `/query` | Bearer token | Create a local extractive query result |
| `GET` | `/query/{query_id}` | Bearer token | Read saved result |
| `GET` | `/query/{query_id}/stream` | Bearer token | SSE framing of saved result; current local prototype emits a completed answer |

Configure `NEUROFLOW_TOKEN` before using protected endpoints. The PostgreSQL candidate is a separate application with a smaller, evolving route surface. Inspect each running app's `/openapi.json` before generating clients.
