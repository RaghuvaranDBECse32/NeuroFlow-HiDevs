# NeuroFlow architecture

## Scope and system boundaries

NeuroFlow accepts knowledge sources, indexes them for hybrid retrieval, answers user questions with cited context, evaluates answer quality, and can turn carefully selected examples into fine-tuning data. PostgreSQL is the durable relational system of record; `pgvector` holds chunk embeddings in PostgreSQL. API handlers coordinate durable work and return identifiers for operations that continue asynchronously. Workers perform extraction, embedding, evaluation, and training orchestration. The frontend consumes the documented HTTP and SSE contracts.

The diagrams describe logical flow, not a commitment to a particular queue, object-storage vendor, extraction library, embedding provider, or LLM vendor. Those components are deploy-time choices and must preserve the contract and idempotency boundaries described here.

## 1. Ingestion subsystem

Ingestion accepts PDF, DOCX, images, CSV, and web URLs. The API validates source type and access policy, records a document and an ingestion run, and places work on a durable asynchronous execution path. Extraction is modality-aware: PDFs and DOCX yield text and layout where available; images pass through OCR/vision extraction; CSV is parsed into meaningful row or table units; URLs are fetched under network and size controls and converted from page content to text. Each extracted unit retains source/page/row/URL provenance. The normalizer removes unusable artifacts without discarding source references. Chunking observes document structure and configured overlap; embedding is batched. Content hashes support idempotency and duplicate detection. New chunks and vectors are committed with document metadata; an existing identical document is linked/reused according to the configured dedupe policy. A document is queryable only after its chunk records, embeddings, and searchable metadata have been committed and its status is `ready`.

```text
User file / URL
      |
      v
POST /ingest --validate type, size, URL policy, auth--> document + run record
      |                                                  |
      +---------------- accepted (202) -----------------+--> durable work queue
                                                            |
                     +--------------------------------------+------------------+
                     |                 |                    |                  |
                PDF/DOCX parser     image OCR/vision      CSV parser       URL fetch + parse
                     +-----------------+--------------------+------------------+
                                       v
                      normalized text + source provenance
                                       |
                                hash / deduplicate
                                       |
                            structure-aware chunking
                                       |
                              batched embeddings
                                       |
            transaction: documents + chunks + pgvector + indexes
                                       |
                           document status = ready
                                       |
                         first queryable vector/chunk
```

Failures are recorded against the run and document with a safe error category. Retriable transient work uses bounded retries and idempotency keys; permanent validation or extraction failures are visible to clients and do not publish partial chunks as ready. Re-ingestion creates a version/run boundary so clients can distinguish source updates from the earlier indexed version.

## 2. Retrieval subsystem

The query handler validates the query and filters, then runs vector similarity, PostgreSQL full-text/keyword search, and metadata filtering concurrently over the caller's authorized corpus. Each candidate list has stable chunk identifiers. Reciprocal Rank Fusion (RRF) combines ranks without assuming comparable raw scores. The configured cross-encoder reranks a bounded candidate set using query/chunk pairs. The context assembler enforces token and source-diversity limits, preserves provenance, and returns the ranked context window used by generation.

```text
User query + corpus scope + filters
                 |
            validate/auth
                 |
        embed query (if needed)
                 |
       +---------+------------------+
       |         |                  |
       v         v                  v
 vector ANN   full-text/keyword   metadata predicates
 search       search (tsvector)   (SQL filters)
       |         |                  |
       +---------+------------------+
                 v
       candidate lists with ranks
                 |
       Reciprocal Rank Fusion
                 |
       bounded cross-encoder rerank
                 |
       token budget + dedupe + provenance
                 |
       ranked context window + retrieval trace
```

Every retrieval branch is constrained by tenant/corpus authorization before results are fused. Empty results are a valid outcome. Search timeouts and partial backend failures are recorded in the trace; the service follows a configured partial-result policy and never broadens access to compensate for a failed filter.

## 3. Generation subsystem

Generation takes the validated query and ranked context, creates a prompt with explicit instructions to ground claims and identify missing evidence, and passes it with generation settings to the model router. Routing considers configured cost tier, latency objective, required capability (such as long context or structured output), and domain policy. The selected provider/model and routing reason are logged. The API can return an accepted query identifier and deliver output progressively over SSE. Input, context references, model/configuration, output, token usage, and timing are persisted as an evaluation log; secrets and provider credentials are never logged. The log is available to the asynchronous evaluator.

```text
query + ranked context + generation options
                    |
              prompt assembly
                    |
       route by cost / capability / domain
                    |
          selected model/provider
                    |
          streamed token events -----> GET /query/{query_id}/stream (SSE)
                    |
             completed answer
                    |
      persist input/context/model/output/usage
                    |
         enqueue evaluation record
```

The stream emits a terminal event for completion or a sanitized error. Disconnecting a client does not erase the recorded generation; cancellation behavior is explicit in the query state and implementation policy.

## 4. Evaluation subsystem

Evaluation is asynchronous so query response latency does not depend on judge execution. A worker consumes completed generation logs, retrieves the exact context and prompt version, and computes faithfulness, answer relevance, context precision, and context recall. Scores use a documented normalized scale from 0 to 1, with evaluator/model/version and evidence or rationale metadata recorded for audit. Missing reference answers or unavailable evidence are represented explicitly rather than silently converted into a high score. Results and evaluation status are persisted in PostgreSQL. Scheduled or incremental aggregation computes rolling metrics by time window and useful dimensions such as model, pipeline, and domain. Judge errors and low-confidence outcomes are visible and can be routed to human review.

```text
completed generation log
          |
  async evaluation queue
          |
  load prompt + retrieved context + answer
          |
  +----------------------+---------------------+
  |                      |                     |
faithfulness       answer relevance      context precision + recall
  +----------------------+---------------------+
                         |
            validate score / judge metadata
                         |
              persist evaluations in Postgres
                         |
            rolling aggregates / dashboards
                         |
            review queue for failures/low confidence
```

## 5. Fine-tuning subsystem

The training-pair builder selects completed evaluation logs only when `faithfulness > 0.8` and `user_rating >= 4`; both conditions are required. It filters for consent, retention eligibility, privacy policy, data quality, and duplicate examples before emitting a versioned JSONL dataset. Training jobs record dataset and base-model versions, configuration, status, and output model identifiers. The training provider executes the job; MLflow tracks experiment/run metadata and evaluation artifacts. A candidate model is not routed to production merely because training completed: it must pass the same evaluation suite against the base model on a suitable held-out set and demonstrate a material improvement for its intended domain/query slice without violating quality, latency, or cost guardrails. Matching future queries can then be routed to the fine-tuned model under a reversible rollout policy.

```text
evaluation logs + user ratings
              |
 eligibility: faithfulness > 0.8 AND rating >= 4
              |
 consent / privacy / quality / duplicate checks
              |
       versioned JSONL dataset
              |
 POST /finetune/jobs -> training provider job
              |                    |
              +---- run metadata/artifacts ----> MLflow
                                   |
                        candidate model evaluation
                                   |
                  compare with base on held-out slice
                                   |
             passes quality + latency + cost gates?
                         /                 \
                       no                   yes
                       |                     |
                  keep base         register controlled route
                                             |
                                 matching future queries -> tuned model
```

## Cross-cutting requirements

- **Authorization:** Apply tenant and corpus scope to every read and write, including retrieval filters and administrative metrics.
- **Reliability:** Make asynchronous operations idempotent; expose durable status and safe error categories; bound retries and payload sizes.
- **Privacy:** Minimize retained prompt data, honor deletion/retention policy, redact credentials and sensitive headers, and gate training on usage rights.
- **Observability:** Correlate request, query, document, pipeline-run, evaluation, and fine-tuning identifiers. Record latency, status, and provider/model versions without leaking secrets.
- **Versioning:** Version chunking, embedding, prompt, evaluator, and model configurations so data and quality results remain interpretable after changes.
- **Security:** Validate web URL fetches against SSRF and redirect abuse; scan uploads as required; enforce content-type and size limits.
