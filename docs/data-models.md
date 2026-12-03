# Data models

The schema below is the logical PostgreSQL model. Use UUID primary keys (serialized as opaque API IDs), `timestamptz` in UTC, foreign keys, and tenant-scoped access controls. Physical table/column naming can be adjusted in implementation as long as API and relationship semantics remain. JSONB is for bounded, versioned configuration or provenance; fields that need filtering or joins remain typed columns. Vector dimension is deployment-configured and must match the selected embedding model. Example DDL types use `vector(1536)` as an initial profile, not a universal model requirement.

## Entity relationship overview

```text
pipelines 1 ---- * pipeline_runs * ---- 0..1 documents 1 ---- * chunks
                                                       |              |
                                                       |              +-- vector embedding
                                                       |
                                                       +---- * evaluations * ---- 0..* training_pairs
                                                                    |
                                                                    +---- * training_pairs

finetune_jobs 1 ---- * training_pairs (dataset membership via job_id when materialized)
```

## `documents`

One logical source and its current indexed version/status. Re-ingestion runs are separate in `pipeline_runs`; source content can be versioned through `source_version` and hashes.

| Column | Type | Constraints / purpose |
|---|---|---|
| `id` | `uuid` | Primary key |
| `tenant_id` | `uuid` | Required; tenant isolation key |
| `corpus_id` | `uuid` | Required; logical search scope |
| `source_type` | `text` | Required; `pdf`, `docx`, `image`, `csv`, `url` |
| `source_uri` | `text` | Nullable for uploaded files; sanitized URL or storage reference |
| `content_hash` | `char(64)` | Required SHA-256 of normalized source identity/content |
| `source_version` | `integer` | Required, positive, increments for reindex |
| `title` | `text` | Nullable |
| `status` | `text` | Required; `queued`, `processing`, `ready`, `failed`, `deleted` |
| `metadata` | `jsonb` | Required, default `{}`; tags and bounded source attributes |
| `created_at` | `timestamptz` | Required |
| `updated_at` | `timestamptz` | Required |
| `deleted_at` | `timestamptz` | Nullable; soft deletion/retention transition |

Indexes: primary key; unique `(tenant_id, corpus_id, content_hash, source_version)`; btree `(tenant_id, corpus_id, status, created_at DESC)`; GIN `metadata` with `jsonb_path_ops` where containment queries are used. `tenant_id` and corpus scope are included in query predicates and row-level security policy.

## `chunks`

Searchable content units belonging to one document version. Keep extracted text access-controlled and subject to retention policy.

| Column | Type | Constraints / purpose |
|---|---|---|
| `id` | `uuid` | Primary key |
| `tenant_id` | `uuid` | Required; denormalized for secure filtering |
| `document_id` | `uuid` | Required FK to `documents(id)` with cascade on hard deletion |
| `ordinal` | `integer` | Required, non-negative position within document version |
| `content` | `text` | Required normalized chunk text |
| `content_hash` | `char(64)` | Required; chunk dedupe/integrity hash |
| `embedding` | `vector(1536)` | Required after indexing; dimension follows embedding profile |
| `embedding_model` | `text` | Required model identifier/version |
| `token_count` | `integer` | Required, non-negative |
| `source_locator` | `jsonb` | Required, default `{}`; page, row, section, URL fragment, offsets |
| `search_vector` | `tsvector` | Generated/stored lexical search representation |
| `created_at` | `timestamptz` | Required |

Indexes: unique `(document_id, ordinal)`; btree `(tenant_id, document_id)`; HNSW or IVFFlat vector index chosen per scale/recall needs, with cosine distance operator class; GIN on `search_vector`; optional GIN on `source_locator` only for measured predicates. Apply tenant/document filters before ranking and consider partitioning by tenant/corpus only when scale warrants it.

## `pipelines`

Versioned ingestion pipeline configuration.

| Column | Type | Constraints / purpose |
|---|---|---|
| `id` | `uuid` | Primary key |
| `tenant_id` | `uuid` | Required |
| `name` | `text` | Required, tenant-unique |
| `description` | `text` | Nullable |
| `version` | `integer` | Required positive version |
| `status` | `text` | Required; `active`, `paused`, `archived` |
| `config` | `jsonb` | Required versioned source/chunk/embed/dedupe settings |
| `created_by` | `uuid` | Nullable actor reference |
| `created_at` | `timestamptz` | Required |
| `updated_at` | `timestamptz` | Required |

Indexes: unique `(tenant_id, name, version)`; btree `(tenant_id, status, updated_at DESC)`; GIN on `config` only if JSON path filtering is required. Pipeline revisions are immutable; edits create a new version.

## `pipeline_runs`

One execution of a pipeline for an optional source/document.

| Column | Type | Constraints / purpose |
|---|---|---|
| `id` | `uuid` | Primary key |
| `tenant_id` | `uuid` | Required |
| `pipeline_id` | `uuid` | Required FK to `pipelines(id)` |
| `document_id` | `uuid` | Nullable FK to `documents(id)` |
| `idempotency_key` | `text` | Nullable; unique within tenant when present |
| `status` | `text` | Required; `queued`, `running`, `succeeded`, `failed`, `cancelled` |
| `stage` | `text` | Nullable current processing stage |
| `counts` | `jsonb` | Required default `{}`; bounded stage counters |
| `error_code` | `text` | Nullable safe category |
| `error_message` | `text` | Nullable sanitized message |
| `started_at` | `timestamptz` | Nullable |
| `completed_at` | `timestamptz` | Nullable |
| `created_at` | `timestamptz` | Required |

Indexes: btree `(tenant_id, pipeline_id, created_at DESC)`; btree `(tenant_id, status, created_at)`; unique partial `(tenant_id, idempotency_key) WHERE idempotency_key IS NOT NULL`.

## `evaluations`

Evaluation of one generated query/answer with its context snapshot or immutable references.

| Column | Type | Constraints / purpose |
|---|---|---|
| `id` | `uuid` | Primary key |
| `tenant_id` | `uuid` | Required |
| `query_id` | `uuid` | Required FK to generation/query log |
| `status` | `text` | Required; `pending`, `completed`, `failed`, `review_required` |
| `faithfulness` | `real` | Nullable, CHECK 0–1 |
| `answer_relevance` | `real` | Nullable, CHECK 0–1 |
| `context_precision` | `real` | Nullable, CHECK 0–1 |
| `context_recall` | `real` | Nullable, CHECK 0–1 |
| `user_rating` | `smallint` | Nullable, CHECK 1–5 |
| `evaluator` | `jsonb` | Required; evaluator/model/prompt version and confidence |
| `evidence` | `jsonb` | Required default `[]`; bounded supporting spans/reasons |
| `error_code` | `text` | Nullable safe category |
| `created_at` | `timestamptz` | Required |
| `completed_at` | `timestamptz` | Nullable |

Indexes: btree `(tenant_id, created_at DESC)`; btree `(tenant_id, status, created_at DESC)`; btree `(tenant_id, faithfulness, user_rating)` for eligibility; btree `(query_id, created_at DESC)`. Enforce one active evaluation per `(query_id, evaluator version)` using a unique constraint or partial index appropriate to retry semantics.

## `training_pairs`

Privacy-cleared prompt/completion examples selected from evaluation logs. Retain provenance and eligibility audit metadata; avoid duplicating raw PII into JSONB.

| Column | Type | Constraints / purpose |
|---|---|---|
| `id` | `uuid` | Primary key |
| `tenant_id` | `uuid` | Required |
| `evaluation_id` | `uuid` | Required FK to `evaluations(id)` |
| `job_id` | `uuid` | Nullable FK to `finetune_jobs(id)`; assigned when included |
| `prompt` | `text` | Required privacy-cleared prompt/context representation |
| `completion` | `text` | Required privacy-cleared target answer |
| `format_version` | `text` | Required JSONL format/schema version |
| `eligibility` | `jsonb` | Required thresholds, consent/policy result, reviewer provenance |
| `content_hash` | `char(64)` | Required deduplication hash |
| `created_at` | `timestamptz` | Required |

Indexes: unique `(tenant_id, content_hash)`; btree `(tenant_id, evaluation_id)`; btree `(job_id)`; btree `(tenant_id, created_at DESC)`. Prompt and completion access requires explicit training-data permission and retention enforcement.

## `finetune_jobs`

Training orchestration record; MLflow stores run-level experiments and artifacts, while this table stores application-visible status and immutable references.

| Column | Type | Constraints / purpose |
|---|---|---|
| `id` | `uuid` | Primary key |
| `tenant_id` | `uuid` | Required |
| `name` | `text` | Required |
| `domain` | `text` | Nullable route domain |
| `status` | `text` | Required; `queued`, `preparing`, `running`, `evaluating`, `succeeded`, `failed`, `cancelled` |
| `base_model` | `text` | Required model identifier/version |
| `candidate_model` | `text` | Nullable after provider registration |
| `dataset_version` | `text` | Nullable immutable dataset identifier |
| `dataset_hash` | `char(64)` | Nullable dataset integrity hash |
| `pair_count` | `integer` | Required, non-negative |
| `config` | `jsonb` | Required thresholds, split, and provider-safe hyperparameters |
| `mlflow_run_id` | `text` | Nullable MLflow run reference |
| `evaluation` | `jsonb` | Required default `{}`; base/candidate results and promotion decision |
| `error_code` | `text` | Nullable safe category |
| `created_at` | `timestamptz` | Required |
| `updated_at` | `timestamptz` | Required |
| `completed_at` | `timestamptz` | Nullable |

Indexes: btree `(tenant_id, created_at DESC)`; btree `(tenant_id, status, created_at)`; btree `(tenant_id, domain, status)`; unique `(mlflow_run_id)` where non-null. Training examples link back to this job through `training_pairs.job_id`.

## Additional generation log

The API contracts and evaluation flow require a durable generation record even though it is not part of the requested core list. Implement a `query_logs` (or equivalent) table with tenant/query ID, query text or protected reference, prompt/config version, retrieved chunk IDs and scores, model/provider, output, token usage, timings, status, user rating, and timestamps. Encrypt/protect sensitive text, define retention and deletion behavior, and index `(tenant_id, created_at DESC)` plus a unique idempotency/query identifier. `evaluations.query_id` references this entity. Avoid duplicating full context in evaluation rows; store immutable chunk/version references or a privacy-controlled snapshot sufficient to reproduce scoring.
