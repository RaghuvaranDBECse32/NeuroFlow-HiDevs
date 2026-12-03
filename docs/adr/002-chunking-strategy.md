# ADR 002: Structure-aware chunking with sentence-boundary default

## Context

Chunk boundaries affect retrieval precision, context completeness, embedding cost, and source traceability. Fixed-size token windows are simple and predictable but can split sentences, tables, and semantic units. Sentence-boundary chunking preserves readable units and is inexpensive, but can combine unrelated sentences or produce variable chunk sizes. Semantic chunking groups text based on topic/embedding change and can improve coherence, but adds compute, tuning, and less predictable boundaries. Different modalities also need structural units such as CSV rows, PDF pages/headings, or image OCR regions.

## Decision

Use sentence-boundary chunking as the default for normalized prose, with a target of approximately 500 tokens and approximately 60 tokens of overlap. Do not split a sentence solely to hit the target; pack adjacent sentences until the target is reached, then begin the next chunk with bounded overlap. Preserve headings and source locators as metadata and include suitable heading context where it improves interpretation. Use modality-aware units for tables/CSV rows and OCR regions, with a bounded fallback for oversized units. Store the chunking strategy/version and token count so results can be compared and reprocessed.

Use fixed-size token windows when exact predictable token budgets or streaming/legacy compatibility dominate and evaluation shows no material grounding loss. Switch a corpus or pipeline to semantic chunking when representative offline evaluation shows a consistent improvement in retrieval/context precision or answer quality large enough to justify added latency and cost. Treat each switch as a versioned reindex; do not mix configurations invisibly within one document version.

## Consequences

- Sentence-aware chunks tend to retain local meaning and are easier to inspect than arbitrary character windows.
- Target and overlap values are starting defaults; they must be tuned against corpus shape and context-window limits.
- Sentence segmentation and tokenization are language dependent; evaluation should include multilingual and OCR-noisy content where relevant.
- Long tables, code blocks, and malformed documents require explicit fallbacks and provenance handling.
- Semantic chunking can improve topic coherence but increases processing cost and introduces model/configuration sensitivity.
- Chunking changes require version metadata, re-embedding, and an index cutover plan to keep retrieval behavior reproducible.
