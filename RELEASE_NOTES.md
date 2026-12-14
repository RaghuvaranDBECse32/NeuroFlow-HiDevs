# NeuroFlow v1.0.0 — proposed release notes

**Status: proposed only.** No Git tag or GitHub Release is claimed.

This release candidate packages a local document Q&A prototype, retrieval and evaluation utilities, configuration-driven pipeline examples, optional PostgreSQL/pgvector and Redis integration, and an early Next.js dashboard. Offline unit tests cover core logic and selected helpers.

Known limitations: current default generation is extractive; semantic embeddings, trained cross-encoder reranking, OCR/audio pipelines, durable distributed workers, production-grade identity/RBAC, full tracing/alerting, and hosted PostgreSQL integration are not verified end to end. The checked-in retrieval benchmark is tiny and synthetic. Dashboard build, container build, and hosted deployment need fresh verification before a production release.
