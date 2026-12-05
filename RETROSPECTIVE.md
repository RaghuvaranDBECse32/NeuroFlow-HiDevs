# NeuroFlow Retrospective

> DRAFT based on what actually happened in this project. Edit it into your own words and fill in the [BRACKETED] items with what you really verified.

## What I built

NeuroFlow is a retrieval-augmented generation (RAG) project. Users upload documents (text, CSV, PDF, DOCX), the system splits them into chunks, finds the chunks that best match a question, and returns grounded passages with their sources. Around that core I added supporting pieces: provider failover with retries and a circuit breaker, a YAML-driven pipeline registry, retrieval metrics (hit rate, MRR, precision, recall, nDCG), hybrid retrieval with reciprocal rank fusion, JSON logging with request IDs and a `/metrics` endpoint, and a dataset export for future fine-tuning that only keeps consented, well-rated examples and removes emails and phone numbers.

## What I verified

- The unit tests pass on GitHub Actions (commit 4300fcf), along with a ruff check and the benchmark script.
- The backend prototype is deployed on Render's free tier at https://neuroflow-hidevs-ccme.onrender.com. I confirmed the home page loads and that the API rejects requests without the token. [Add: whether you successfully ingested a file and got passages back.]
- [Add only if true: the Next.js dashboard build passed in CI.]
- [Add only if true: `docker compose up --build` ran successfully. If you did not run it, do not claim it.]

## Problems I hit and how I fixed them

1. **A missing import broke CI.** `backend/production.py` used `StreamingResponse` without importing it. Ruff caught it in GitHub Actions, and one added import line fixed it. This showed me why automated checks matter: the bug would have crashed the streaming route at runtime.
2. **A test depended on the clock.** A circuit-breaker test failed because it assumed the machine had been running for more than 30 seconds. I changed it to use an explicit past timestamp so it no longer depends on uptime.
3. **A package shadowed a module.** `evaluation/metrics/` (a package) hid `evaluation/metrics.py`, so my new functions could not be imported. I moved them into the package.
4. **Deployment config mistakes.** Render's first build failed because it looked for `requirements.txt` in the repo root, but mine is in `backend/`. I corrected the build command. I also had to learn that Render reads environment variables from its dashboard, not from a `.env` file, and that a token must be rotated after it appears in a screenshot.

## Measured results and their limits

The benchmark runs 6 hand-written questions against a 6-chunk corpus using keyword matching. It scored well, but that set is tiny and I wrote it myself, so it is a smoke test and not evidence of real-world retrieval quality. There are no real embeddings and no LLM judge in these numbers.

## What is not done

- No PostgreSQL/pgvector or Redis deployment; the live app uses SQLite and keyword matching, and its data resets on restart.
- No fine-tuning run. The dataset export is tested, but the training script was never executed.
- No real embeddings, cross-encoder reranker, OCR, or audio transcription.
- No distributed tracing or alerting rules.
- [Dashboard and Docker status, if not verified.]

## What I would do next

Run the PostgreSQL/pgvector stack with Docker Compose and verify it end to end, add real embeddings and a labelled benchmark of realistic size, connect the dashboard to the deployed backend with proper CORS, and run a genuine fine-tuning experiment with measured before-and-after results.

## What I learned

Automated checks catch mistakes that manual testing misses, deployment problems are usually configuration and not code, and an honest list of what is unfinished is more useful than an inflated claim.
