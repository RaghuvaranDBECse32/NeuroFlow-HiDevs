-- PostgreSQL + pgvector schema (Task 2). Apply with: psql "$DATABASE_URL" -f 001_init.sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS documents (
  id UUID PRIMARY KEY, title TEXT NOT NULL, source_type TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS chunks (
  id UUID PRIMARY KEY, document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
  text TEXT NOT NULL, embedding vector(1536), tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED);
CREATE INDEX IF NOT EXISTS chunks_embedding_idx ON chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING gin (tsv);
CREATE TABLE IF NOT EXISTS queries (
  id UUID PRIMARY KEY, query TEXT NOT NULL, answer TEXT, model TEXT, created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS evaluations (
  id UUID PRIMARY KEY, query_id UUID NOT NULL REFERENCES queries(id) ON DELETE CASCADE,
  faithfulness REAL, answer_relevance REAL, context_precision REAL, context_recall REAL,
  user_rating SMALLINT, consent_for_training BOOLEAN NOT NULL DEFAULT FALSE);
CREATE TABLE IF NOT EXISTS training_jobs (
  id UUID PRIMARY KEY, status TEXT NOT NULL, dataset_path TEXT, base_model TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
