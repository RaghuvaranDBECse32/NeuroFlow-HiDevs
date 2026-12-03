# ADR 004: Policy-based model routing by capability, domain, cost, and latency

## Context

NeuroFlow serves queries with different complexity, latency needs, and domain constraints. A single premium model can be wasteful; always choosing the lowest-cost model can harm complex reasoning, long-context synthesis, or structured output. Routing must be explainable, measured, and fail safely when a tier is unavailable. Fine-tuned candidates should only enter the route after demonstrating held-out improvement over the base model for their intended slice.

## Decision

Define three logical tiers rather than hard-coding vendor names: **economy** (lowest cost/latency for simple grounded lookups), **standard** (default quality/cost balance), and **premium** (highest capability for complex synthesis, ambiguity, or difficult reasoning). Maintain a registry of model capabilities, context limits, cost/latency estimates, supported output modes, domain allowlists, and availability. A deterministic policy selects a candidate by domain eligibility and required capability first, then user/deployment cost ceiling and latency objective. If a selected tier is unavailable, fall back only to a registered compatible model and record the fallback reason. Prompt and retrieval policy remain model-independent where possible.

Fine-tuned models are registered as domain-specific candidates only after held-out evaluation beats the base model for the target slice and passes quality, latency, privacy, and cost gates. Start with a controlled canary; keep a one-step route rollback. Log the selected model, registry version, route reason, and fallback without logging provider secrets.

### Routing matrix

| Query type | Preferred tier/model class | Reason and fallback |
|---|---|---|
| Direct lookup with one clear supporting chunk | Economy | Lowest cost/latency; use standard if confidence/grounding checks fail |
| FAQ or short procedural answer | Economy | Usually bounded synthesis; standard for multi-step instructions or weak evidence |
| Multi-document comparison or synthesis | Standard | Balanced context handling and reasoning; premium for high ambiguity or dense evidence |
| Long-context query near standard model limit | Premium with verified context capacity | Avoid truncation; standard only if context can be safely reduced without losing evidence |
| Ambiguous query requiring clarification or nuanced reasoning | Premium | Stronger reasoning; standard fallback with uncertainty disclosure if unavailable |
| Strict JSON/schema-constrained output | Tier with verified structured-output support, usually standard | Capability is the first gate; premium if schema complexity or reasoning warrants it |
| Domain-specific query with validated tuned model | Domain fine-tuned candidate | Use only on matching domain/slice after evaluation; otherwise standard base model |
| Sensitive/high-impact domain | Approved domain allowlist, normally premium plus review policy | Policy gate overrides cost preference; no unapproved model fallback |

## Consequences

- Tiering makes cost and quality trade-offs explicit and allows model vendors to change without changing API contracts.
- Registry metadata and route reasons are required operational data; stale capability/cost estimates can produce bad decisions.
- Query classification can be wrong; route conservatively for uncertain or high-impact inputs and monitor disagreement/outcomes.
- Premium fallback may increase spend and latency; enforce tenant budgets and service objectives.
- Fine-tuned models require domain boundaries, held-out comparisons, canary monitoring, and fast rollback to avoid regression or leakage.
- Routing quality must be measured by query slice, not only by a single global average.
