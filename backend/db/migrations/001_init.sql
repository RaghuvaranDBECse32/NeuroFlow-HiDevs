-- PostgreSQL + pgvector schema aligned with backend.production (Task 2).
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  source_type TEXT NOT NULL DEFAULT 'text',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
  id TEXT PRIMARY KEY,
  document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  content TEXT NOT NULL,
  embedding vector(384) NOT NULL,
  search_vector tsvector GENERATED ALWAYS AS (to_tsvector('simple', content)) STORED,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS chunks_search_gin ON chunks USING gin (search_vector);
CREATE INDEX IF NOT EXISTS chunks_document_idx ON chunks (document_id);

CREATE TABLE IF NOT EXISTS queries (
  id TEXT PRIMARY KEY,
  query TEXT NOT NULL,
  answer TEXT,
  model TEXT,
  status TEXT NOT NULL DEFAULT 'queued',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS evaluations (
  id UUID PRIMARY KEY,
  query_id TEXT NOT NULL REFERENCES queries(id) ON DELETE CASCADE,
  faithfulness REAL CHECK (faithfulness BETWEEN 0 AND 1),
  answer_relevance REAL CHECK (answer_relevance BETWEEN 0 AND 1),
  context_precision REAL CHECK (context_precision BETWEEN 0 AND 1),
  context_recall REAL CHECK (context_recall BETWEEN 0 AND 1),
  user_rating SMALLINT CHECK (user_rating BETWEEN 1 AND 5),
  consent_for_training BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS training_jobs (
  id UUID PRIMARY KEY,
  status TEXT NOT NULL,
  dataset_path TEXT,
  base_model TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
