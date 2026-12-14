# Troubleshooting

## `503 Configure NEUROFLOW_TOKEN`

Set a non-empty `NEUROFLOW_TOKEN` in the process environment, then restart the API. Do not put a real token in a committed `.env.example`.

## `401 Unauthorized`

Send `Authorization: Bearer <token>` and ensure it exactly matches the server's configured token.

## File upload returns `415` or `422`

Check the extension and content. The prototype supports a limited extraction set; scanned PDFs may have no text layer, and OCR/audio integrations are optional or absent. Uploads are size bounded.

## Candidate API fails at startup

The production candidate requires `DATABASE_URL`, `REDIS_URL`, and installed production dependencies. Ensure PostgreSQL has the pgvector extension available and the database is reachable from the API container. The candidate Docker Compose and image have not been runtime-validated in this workspace.

## Pipeline test cannot find YAML

The registry resolves relative configuration paths from the repository root based on its own module location. For custom registries, pass an absolute path.

## API tests are skipped locally

The test module skips when FastAPI's test client cannot import. Use a clean virtual environment and install `backend/requirements.txt`; inspect the underlying import error. A skip is not a passing API integration test.

## Dashboard cannot reach the API

Set `NEXT_PUBLIC_API_URL` at build time and configure backend `CORS_ORIGINS` to include the dashboard origin. Do not use wildcard CORS for an authenticated production deployment.
