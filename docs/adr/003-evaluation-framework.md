# ADR 003: Automated LLM-as-judge with calibrated human review

## Context

NeuroFlow needs repeatable, asynchronous measures of faithfulness, answer relevance, context precision, and context recall. Human-only annotation offers valuable judgment but is slow, costly, and hard to apply continuously at production volume. Automated LLM-as-judge scoring scales and gives quick feedback, but judges can be biased, inconsistent, prompt-sensitive, vulnerable to position effects, or unable to recognize specialized facts. A single score can hide uncertainty and can become a misleading optimization target.

## Decision

Use an automated evaluator as the routine first pass and retain targeted human annotation for calibration, disputed cases, low-confidence results, safety-sensitive domains, and periodic quality audits. Persist each metric separately on a normalized 0–1 scale with evaluator/model/prompt version, input references, confidence, and bounded rationale/evidence. Keep metric definitions explicit: faithfulness checks support in supplied context; answer relevance checks response to the query; context precision checks useful retrieved context among supplied context; context recall checks coverage of reference-relevant evidence when a reference is available. Do not report context recall as a confident score when no usable reference/evidence exists.

Detect judge failures through a maintained human-labeled calibration set, agreement and drift tracking by domain, repeated/perturbed scoring on a sample, score-distribution and missingness monitoring, citation/evidence spot checks, and alerts on evaluator version changes. Mark low-confidence or contradictory outcomes `review_required`; never silently coerce evaluator failures to a passing score. A changed judge or rubric gets a new version and a backtest before becoming the default. Fine-tuning eligibility uses the strict policy `faithfulness > 0.8 AND user_rating >= 4`, plus consent, privacy, and quality gates; evaluator output alone does not establish training eligibility.

## Consequences

- Automated scoring provides broad asynchronous coverage and trend visibility at lower marginal annotation cost.
- Judge versions and evidence are needed to reproduce scores and interpret rolling aggregates.
- Calibration and human review remain necessary; an automated score is a noisy signal, not ground truth.
- LLM judges can reward verbosity, favor their own style, be prompt-injected by retrieved content, miss domain errors, or vary across runs; constrained rubrics and isolated judge prompts reduce but do not eliminate these risks.
- Human review has scheduling and sampling costs; the review policy should prioritize uncertainty and impact rather than only low scores.
- Training gates that consume scores must be audited against human labels to detect score gaming and quality regressions.
