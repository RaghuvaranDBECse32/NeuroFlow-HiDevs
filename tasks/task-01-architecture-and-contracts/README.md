# Task 1: Architecture and contracts

## Summary

Establish NeuroFlow's shared system design before production implementation. This task defines subsystem boundaries and data flows, versionable REST/SSE contracts, the core persistence model, and four architecture decisions that guide the remaining project work.

## Checklist

- [x] Document ingestion, retrieval, generation, evaluation, and fine-tuning flows.
- [x] Specify request/response schemas, authentication, limits, and errors for the initial API surface.
- [x] Define relational, JSONB, and vector entities and their relationships.
- [x] Record vector store, chunking, evaluation, and model-routing decisions.
- [x] Establish shared repository folders and the 20-task path convention.
- [ ] Review these contracts against implementation as later tasks land; record intentional changes in the relevant ADR or contract.

## Shared repository convention

All 20 tasks share the repository. Put task-specific notes and artifacts under `tasks/task-NN-short-name/` (for example, `tasks/task-02-ingestion/`). Keep production code in shared subsystem directories such as `backend/`, `pipelines/`, and `evaluation/`; do not create a separate copy of the application for each task. Task names and ordering beyond Task 1 are assigned as the project roadmap is finalized.
