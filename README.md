# NeuroFlow

NeuroFlow is a retrieval-augmented generation (RAG) platform for ingesting heterogeneous knowledge sources, retrieving grounded context, generating answers, evaluating quality, and improving domain models through controlled fine-tuning. This repository is the shared home for the 20-task project: each task gets a path under `tasks/`, while the implementation and durable design documents remain organized by subsystem.

## Architecture at a glance

```text
Sources -> Ingestion -> PostgreSQL + pgvector -> Retrieval -> Model router -> Answer
                                                  |                         |
                                                  +---- evaluation logs <----+
                                                             |
                                              evaluations -> training data -> fine-tuning
```

PostgreSQL is the system of record for document metadata, chunks, pipeline runs, evaluations, and training jobs. `pgvector` stores searchable chunk embeddings alongside relational metadata. Retrieval combines vector, lexical, and metadata signals, then reranks the fused candidates. Evaluation runs asynchronously; only selected high-quality, positively rated examples are eligible for training. See the architecture and ADRs for boundaries, assumptions, and trade-offs.

## Repository layout

```text
backend/                              API and service implementation
frontend/                             User-facing application
pipelines/                            Ingestion and processing pipeline definitions
evaluation/                           Evaluation workers and scoring
infra/                                Deployment and infrastructure configuration
docs/architecture.md                  Subsystem diagrams and responsibilities
docs/api-contracts.md                 REST and streaming API contracts
docs/data-models.md                   Relational, JSONB, and vector data model
docs/adr/                              Architecture decision records
tasks/task-01-architecture-and-contracts/  This task's scope and checklist
tasks/task-XX-.../                    Future task deliverables (one path per task)
```

## Task roadmap

The project is planned as 20 tasks in one repository. Create one descriptive `tasks/task-NN-.../` directory per task; task-specific notes and deliverables live there, while shared code stays in the subsystem directories above. Task 1 establishes architecture, API contracts, data models, and decisions for the remaining work. The remaining task names and sequencing can be added as those assignments are defined.

## Features

- Local FastAPI prototype for PDF, DOCX, CSV, text ingestion and lexical retrieval.
- Optional async PostgreSQL/pgvector and Redis production candidate.
- Hybrid retrieval candidate, reciprocal rank fusion and configurable OpenAI-compatible generation.
- Provider-neutral generation helpers, citation formatting and bounded prompt assembly.
- YAML pipeline registry and in-process resilience primitives.
- Retrieval metric helpers and optional RAGAS adapter.

This is an evolving guided-project implementation, not a claim that all 20 production tasks are complete. See [task completion evidence](docs/TASK_COMPLETION.md).

## Technology stack

Python, FastAPI, SQLite for the local prototype, PostgreSQL with pgvector and Redis for the candidate deployment, and a Next.js dashboard with a static HTML fallback. The Compose candidate includes Nginx, MLflow, and Prometheus; production tracing and a durable worker stack remain incomplete.

## Installation

Create a virtual environment and install `backend/requirements.txt`. Configure `NEUROFLOW_TOKEN` to a nonempty random secret, then run `uvicorn backend.main:app`. The local app uses a SQLite file in the working directory. Do not expose this single-user prototype publicly.

## Configuration

The local app reads `NEUROFLOW_TOKEN` and optional `NEUROFLOW_DB`. The candidate app additionally reads `DATABASE_URL`, `REDIS_URL`, `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY`. Set secrets in the environment; `.env.example` contains names only. The candidate requires `backend/requirements.production.txt` and reachable PostgreSQL/Redis services.

## Usage

Open the local root page, enter the bearer token, upload a supported document, and ask a question. The local prototype uses lexical matching and extractive output. Candidate PostgreSQL and provider paths are separate and require their external services. Named pipeline configurations are in `configs/pipelines.yaml`.

## API documentation

See [API contracts](docs/api-contracts.md) for intended contracts. The running FastAPI application publishes its implementation schema at `/docs`; candidate routes can differ from the design contracts and must be reconciled before production use.

## Testing and evaluation

Run `python -m unittest discover -s tests -v` for offline unit tests and `python -m compileall -q backend evaluation pipelines` for syntax checks. Retrieval metrics and lexical evaluation proxies are helpers, not evidence of target quality. Quality figures must come from a documented benchmark run; none are claimed here.

## Deployment and limitations
The local app uses SQLite and keyword matching. The Compose configurations are candidates and have not been validated by building/running containers in this environment. A historical Render URL may exist, but current live health is unverified. No GitHub release, production quality target, fine-tuning run, or deployment verification is claimed. Review [deployment notes](docs/deployment.md), [production candidate limitations](docs/PRODUCTION_CANDIDATE.md), and [task completion evidence](docs/TASK_COMPLETION.md) before use.

## Design documents

- [Architecture](docs/architecture.md)
- [API contracts](docs/api-contracts.md)
- [Data models](docs/data-models.md)
- [ADR 001: Vector store](docs/adr/001-vector-store.md)
- [ADR 002: Chunking strategy](docs/adr/002-chunking-strategy.md)
- [ADR 003: Evaluation framework](docs/adr/003-evaluation-framework.md)
- [ADR 004: Model routing](docs/adr/004-model-routing.md)

## Development baseline

A runnable-design local prototype has been added; see [status and setup](docs/DEVELOPMENT_STATUS.md) for scope and limitations. Original architecture remains the target, not the current implementation.

## Optional production candidate
See [implementation status and setup](docs/PRODUCTION_CANDIDATE.md). The original baseline remains available.

## Submission checklist (update as you verify)

- [x] Offline unit tests run locally (29 tests: 24 passed, 5 skipped because local FastAPI/httpx installations are broken)
- [x] Retrieval benchmark script and tiny synthetic measurements recorded
- [ ] Latest GitHub Actions status verified
- [ ] Docker Compose images built and services exercised
- [ ] Next.js dashboard build verified
- [ ] Live deployment health and authenticated user flow re-verified
- [ ] Retrospective finalized from your own verified experience
