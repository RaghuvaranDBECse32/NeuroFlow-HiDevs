# ADR 001: PostgreSQL with pgvector as the initial vector store

## Context

NeuroFlow needs approximate semantic search over chunk embeddings, metadata filters, keyword search, and transactional consistency between source records, chunks, and vectors. The initial system benefits from a small operational footprint and the ability to combine relational authorization predicates with vector and full-text retrieval. Dedicated vector systems such as Pinecone, Weaviate, and Qdrant offer purpose-built vector operations and may provide stronger scaling or specialized filtering at larger workloads, but add a separate service, synchronization boundary, and operational contract.

## Decision

Use PostgreSQL with the `pgvector` extension as the initial durable vector store. Store vectors on `chunks` with tenant, corpus, and document keys; use PostgreSQL full-text search and relational predicates for the parallel keyword and metadata retrieval paths. Fuse results in the retrieval service and rerank a bounded candidate set. Choose HNSW or IVFFlat based on measured data volume, update pattern, recall, and resource use. Pin the embedding model and vector dimension for each index/profile; re-embedding is an explicit migration, not an in-place silent model swap.

Reconsider a dedicated vector database when measured query latency, index build/update cost, recall, storage isolation, or independent horizontal scaling cannot meet service objectives on an appropriately tuned PostgreSQL deployment. A move requires a dual-read/shadow benchmark, authorization/filter parity, backfill verification, and a rollback path.

## Consequences

- Relational data and vectors share transactions and backup/recovery procedures; metadata filters and ownership checks are straightforward.
- One database reduces initial infrastructure and synchronization complexity, while keeping hybrid search close to source metadata.
- Vector workload competes with transactional workload for memory, CPU, and I/O; index tuning and query plans must be monitored.
- PostgreSQL ANN behavior and filtered recall must be benchmarked on representative tenant distributions; a vector index alone does not guarantee the desired latency or recall.
- Capacity growth may require partitioning, replicas, a separate retrieval read path, or migration to a dedicated vector store.
- Embedding dimension/model changes need a versioned profile, re-embedding plan, and index cutover.
