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

## Getting started

This task establishes design documentation and repository structure; it does not yet define runnable services or environment-specific commands. Begin implementation in the corresponding subsystem directory and keep API behavior aligned with `docs/api-contracts.md`. Configuration secrets belong in environment variables and must not be committed.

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
