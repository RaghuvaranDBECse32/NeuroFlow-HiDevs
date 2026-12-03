# REST API contracts

This document defines the initial version-neutral JSON contracts. All JSON timestamps are RFC 3339 UTC strings. IDs are opaque strings. Unknown request fields should be rejected or ignored consistently and documented by the implementation. Responses use `application/json`, except the event stream. Examples of enumerated fields are illustrative but normative where stated. Authentication is bearer-token based unless a deployment maps an equivalent identity mechanism; authorization is tenant/corpus scoped. Rate limits below are per authenticated tenant and return `429` with `Retry-After` when exceeded. Limits are starting defaults and are configurable per deployment.

## Common error response

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "A concise, safe explanation",
    "request_id": "req_opaque",
    "details": [{"field": "source", "reason": "unsupported_type"}]
  }
}
```

`details` is optional and must not disclose secrets or internal stack traces. Common codes: `400 VALIDATION_ERROR`, `401 UNAUTHENTICATED`, `403 FORBIDDEN`, `404 NOT_FOUND`, `409 CONFLICT`, `413 PAYLOAD_TOO_LARGE`, `415 UNSUPPORTED_MEDIA_TYPE`, `422 UNPROCESSABLE_ENTITY`, `429 RATE_LIMITED`, `500 INTERNAL_ERROR`, `502 UPSTREAM_ERROR`, `503 SERVICE_UNAVAILABLE`, and `504 UPSTREAM_TIMEOUT`.

## `POST /ingest`

Accepts a file upload or web URL and starts an asynchronous ingestion run. File requests use `multipart/form-data` with a `file` part and a JSON `metadata` part; URL requests use JSON. Exactly one source is required. The maximum body size and allowed URL schemes/hosts are deployment-configured.

**Request JSON (URL form):**

```json
{
  "source": {"type": "url", "url": "https://example.org/guide"},
  "metadata": {"title": "Guide", "tags": ["support"], "attributes": {"team": "care"}},
  "pipeline_id": "pipe_optional",
  "idempotency_key": "client-generated-key"
}
```

Schema: `source` is required; `source.type` is `url`; `source.url` is an absolute HTTPS URL. For multipart, `source` is replaced by a file part whose extension and media type must identify PDF, DOCX, image, or CSV. `metadata` is an optional object with optional `title` string, `tags` string array, and `attributes` JSON object. `pipeline_id` and `idempotency_key` are optional strings.

**Response `202`:** `{"document_id":"doc_123","run_id":"run_123","status":"queued","status_url":"/pipelines/pipe_1/runs"}`. Fields: all strings; status is `queued` or `processing`.

**Errors:** common errors; additionally `409 IDEMPOTENCY_CONFLICT` for reused key with a different payload, `422 UNSUPPORTED_SOURCE` or `422 URL_REJECTED` for unsupported content/policy, `413 PAYLOAD_TOO_LARGE`. **Auth:** required. **Rate limit:** 30 requests/minute/tenant; upload bytes separately bounded by deployment configuration.

## `POST /query`

Starts retrieval and generation. `stream` controls whether an SSE stream can be opened for the resulting query; the query itself is accepted as a durable asynchronous resource.

**Request:**

```json
{
  "query": "How do I rotate an API key?",
  "corpus_ids": ["corpus_1"],
  "filters": {"tags": ["support"], "attributes": {"product": "core"}},
  "top_k": 8,
  "context_token_limit": 6000,
  "model_preferences": {"max_cost_tier": "standard", "domain": "support"},
  "stream": true,
  "user_rating": null
}
```

Schema: `query` required non-empty string (maximum 20,000 chars). `corpus_ids` optional string array; omitted means the caller's authorized default corpus. `filters` optional object with optional `tags` string array and `attributes` JSON object. `top_k` optional integer 1–50 (default 8). `context_token_limit` optional positive integer bounded by deployment. `model_preferences` optional object with `max_cost_tier` in `economy|standard|premium` and `domain` string. `stream` optional boolean (default true). `user_rating` optional integer 1–5, normally supplied as later feedback; null/absent means not rated.

**Response `202`:** `{"query_id":"qry_123","status":"queued","stream_url":"/query/qry_123/stream","status_url":"/query/qry_123"}`. The status endpoint is reserved for a future contract; clients use stream for this API version.

**Errors:** common errors; additionally `422 QUERY_TOO_LONG`, `422 INVALID_FILTER`, `503 RETRIEVAL_UNAVAILABLE`. **Auth:** required. **Rate limit:** 60 requests/minute/tenant.

## `GET /query/{query_id}/stream` (SSE)

Streams the status and answer for a query created by `POST /query`. Query path parameter is required. `Last-Event-ID` may be sent to resume from a retained event ID. Response content type is `text/event-stream`; keep-alive comments may be emitted. Events use `id`, `event`, and JSON `data` fields.

Event schemas:

```text
event: status
data: {"query_id":"qry_123","status":"retrieving"}

event: token
data: {"query_id":"qry_123","text":"Rotate the key from"}

event: sources
data: {"query_id":"qry_123","sources":[{"chunk_id":"chk_9","document_id":"doc_2","title":"Key guide","uri":"https://example.org/guide","page":3,"score":0.91}]}

event: done
data: {"query_id":"qry_123","answer":"...","model":"model-id","usage":{"input_tokens":1200,"output_tokens":180}}

event: error
data: {"query_id":"qry_123","code":"UPSTREAM_TIMEOUT","message":"Generation timed out"}
```

The `token` event `text` is an incremental string. `sources` may be sent before or after tokens, but must precede `done`. `done` is terminal; `error` is terminal. A reconnect replays retained events where supported, otherwise returns the latest terminal result. **Success:** `200` event stream. **Errors before stream:** common errors plus `410 STREAM_EXPIRED`. **Auth:** required and must own the query. **Rate limit:** 30 concurrent streams/tenant and 120 stream opens/minute/tenant.

## `GET /evaluations`

Lists evaluation records for authorized queries. Query parameters: `page_size` (1–100, default 25), `page_token` opaque, `from` and `to` RFC 3339 timestamps, `model`, `pipeline_id`, and `status` (`completed|failed|pending`).

**Response `200`:** `{"items":[{"evaluation_id":"eval_1","query_id":"qry_1","status":"completed","scores":{"faithfulness":0.92,"answer_relevance":0.88,"context_precision":0.81,"context_recall":0.76},"evaluator":{"name":"judge","version":"v2"},"created_at":"2026-01-01T00:00:00Z"}],"next_page_token":null}`. `items` array may be empty; scores are nullable numbers in [0,1] until complete; `next_page_token` is string or null.

**Errors:** common errors; `400 INVALID_PAGE_TOKEN`, `422 INVALID_TIME_RANGE`. **Auth:** required; evaluation-read permission. **Rate limit:** 120 requests/minute/tenant.

## `GET /evaluations/aggregate`

Returns rolling aggregates. Query parameters: `window` required (`24h|7d|30d|90d`), optional `from`, `to`, `model`, `pipeline_id`, and `domain`.

**Response `200`:** `{"window":{"from":"2026-01-01T00:00:00Z","to":"2026-01-08T00:00:00Z"},"count":120,"scores":{"faithfulness":{"mean":0.89,"count":118},"answer_relevance":{"mean":0.84,"count":120},"context_precision":{"mean":0.78,"count":116},"context_recall":{"mean":0.74,"count":116}},"group_by":[]}`. Means are nullable [0,1]; counts are non-negative integers. `group_by` is an array of configured breakdown objects when requested/supported.

**Errors:** common errors; `400 INVALID_WINDOW`, `422 INVALID_TIME_RANGE`. **Auth:** required; metrics/evaluation-read permission. **Rate limit:** 60 requests/minute/tenant.

## `POST /pipelines`

Creates a named, versioned ingestion pipeline configuration.

**Request:** `{"name":"support-docs","description":"Support content","source_types":["pdf","docx","image","csv","url"],"chunking":{"strategy":"semantic","target_tokens":500,"overlap_tokens":60},"embedding":{"model":"embedding-model-id","dimensions":1536},"dedupe":{"enabled":true,"scope":"tenant"},"schedule":null}`. Required: `name` (1–120 chars), `source_types` non-empty array of allowed types. Optional: `description` string; `chunking.strategy` in `fixed|sentence|semantic`, positive `target_tokens`, non-negative `overlap_tokens`; `embedding.model` string and positive `dimensions`; `dedupe.enabled` boolean and `scope` in `tenant|corpus`; `schedule` cron string or null. Unknown configuration keys are rejected.

**Response `201`:** `{"id":"pipe_1","name":"support-docs","version":1,"status":"active","created_at":"2026-01-01T00:00:00Z"}`.

**Errors:** common errors; `409 PIPELINE_NAME_EXISTS`, `422 INVALID_PIPELINE_CONFIG`. **Auth:** required; pipeline-write permission. **Rate limit:** 20 requests/minute/tenant.

## `GET /pipelines/{id}/runs`

Lists runs for the pipeline ID. Query parameters: `page_size` (1–100, default 25), `page_token`, `status` (`queued|running|succeeded|failed|cancelled`), `from`, `to`.

**Response `200`:** `{"items":[{"run_id":"run_1","pipeline_id":"pipe_1","status":"succeeded","document_id":"doc_1","started_at":"2026-01-01T00:00:00Z","completed_at":"2026-01-01T00:00:04Z","counts":{"chunks_created":12,"chunks_skipped":2},"error":null}],"next_page_token":null}`. `error` is null or `{code,message}` with safe text; timestamps may be null before start/completion.

**Errors:** common errors; `400 INVALID_PAGE_TOKEN`; `404 PIPELINE_NOT_FOUND`. **Auth:** required; pipeline-read permission. **Rate limit:** 120 requests/minute/tenant.

## `POST /finetune/jobs`

Creates a fine-tuning job from eligible evaluation examples.

**Request:** `{"name":"support-v1","domain":"support","base_model":"base-model-id","filters":{"from":"2026-01-01T00:00:00Z","to":"2026-02-01T00:00:00Z","pipeline_id":"pipe_1"},"min_faithfulness":0.8,"min_user_rating":4,"validation_split":0.1,"hyperparameters":{"epochs":3}}`. Required: `name`, `base_model`. Optional `domain`; `filters` with RFC 3339 `from`/`to` and pipeline ID; thresholds default to strict `faithfulness > 0.8` and `user_rating >= 4` (request values may only tighten configured policy); `validation_split` in (0,0.5); provider-supported `hyperparameters` object. Eligibility also requires consent/retention policy and privacy checks.

**Response `202`:** `{"job_id":"ftj_1","status":"queued","eligible_pair_count":240,"created_at":"2026-02-01T00:00:00Z"}`. Count can be zero; zero eligible examples transitions the job to a failed validation status without starting training.

**Errors:** common errors; `409 JOB_ALREADY_RUNNING`, `422 NO_ELIGIBLE_DATA`, `422 INVALID_TRAINING_CONFIG`, `503 TRAINING_PROVIDER_UNAVAILABLE`. **Auth:** required; finetune-write permission. **Rate limit:** 5 requests/hour/tenant.

## `GET /finetune/jobs/{id}`

Returns job state and artifacts for an authorized job.

**Response `200`:** `{"job_id":"ftj_1","name":"support-v1","status":"running","base_model":"base-model-id","candidate_model":null,"dataset":{"version":"ds_5","pair_count":240,"sha256":"hex"},"progress":{"completed_steps":30,"total_steps":100},"mlflow_run_id":"run-id","evaluation":{"base_score":null,"candidate_score":null,"passed":null},"created_at":"2026-02-01T00:00:00Z","updated_at":"2026-02-01T00:10:00Z","error":null}`. Status is `queued|preparing|running|evaluating|succeeded|failed|cancelled`; progress/evaluation fields may be null until known; `error` is null or a safe `{code,message}`.

**Errors:** common errors; `404 FINETUNE_JOB_NOT_FOUND`. **Auth:** required; finetune-read permission. **Rate limit:** 120 requests/minute/tenant.

## `GET /health`

Liveness/readiness summary for orchestration. No request body. Readiness checks use bounded timeouts and disclose no secrets.

**Response `200`:** `{"status":"ok","checks":{"api":"ok","postgres":"ok","vector":"ok","workers":"ok"},"timestamp":"2026-01-01T00:00:00Z"}`. **Degraded response `503`:** same shape with `status:"degraded"` and affected check values `degraded|unavailable`.

**Errors:** `503 SERVICE_UNAVAILABLE`. **Auth:** none for liveness endpoint; deployments may restrict readiness to private network. **Rate limit:** 60 requests/minute/source IP.

## `GET /metrics`

Returns operational metrics in Prometheus text exposition format (`text/plain; version=0.0.4; charset=utf-8`). No request body. Metric names and labels are implementation-defined, stable once published, and must not contain user IDs, raw queries, document text, or other high-cardinality/sensitive values.

**Response `200`:** Prometheus text, for example `neuroflow_http_requests_total{method="GET",status="200"} 42`. **Errors:** `401 UNAUTHENTICATED`, `403 FORBIDDEN`, `503 SERVICE_UNAVAILABLE`. **Auth:** required by default; a deployment may expose it only to a trusted private scrape network. **Rate limit:** 30 requests/minute/scraper identity.
