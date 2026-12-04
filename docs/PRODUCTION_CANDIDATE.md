# Production candidate — verification and limitations

The existing SQLite baseline remains intact. The optional `backend.production`
application adds async PostgreSQL/pgvector, Redis health checks, three retrieval
queries with reciprocal rank fusion, and an OpenAI-compatible generation endpoint.
Hash embeddings are a lexical approximation, not a trained semantic model.

Copy `.env.example` to `.env`, configure a strong NEUROFLOW_TOKEN,
POSTGRES_PASSWORD, DATABASE_URL (postgresql://postgres:PASSWORD@db/neuroflow),
LLM_BASE_URL, LLM_MODEL and LLM_API_KEY. Never commit .env.
Run `docker compose --env-file .env -f infra/docker-compose.prod.yml up --build`.
The production candidate listens on localhost:8000. See /docs for its API.
No external deployment or provider calls were performed during packaging.

| Task | Candidate status |
|---|---|
| 01 | Original documentation retained |
| 02 | Partial: async database, vector extension and Redis; no MLflow or migrations |
| 03 | Partial: one configurable compatible provider |
| 04 | Baseline file extraction retained; production text endpoint only |
| 05 | Partial: three retrieval queries and RRF; no cross-encoder |
| 06 | Partial: generation and source IDs; baseline SSE only |
| 07 | Partial: retrieval metrics; no RAGAS or judge |
| 08 | Missing named pipeline configuration |
| 09 | Missing fine-tuning |
| 10 | Partial: concurrency limit and provider timeout |
| 11 | Baseline HTML only; no Next.js |
| 12 | Missing tracing and alerts |
| 13 | Partial: bearer authentication and bounded input |
| 14 | Core and metric unit tests; no integration/load evidence |
| 15 | Candidate Docker configuration; not executed |
| 16 | Existing CI retained |
| 17 | Not deployed |
| 18 | No measured quality improvement |
| 19 | Partial: generated FastAPI OpenAPI and documentation; no SDK |
| 20 | No release or submission verification |

Official task instructions have not been independently confirmed.
Do not submit this package as completed production work.
