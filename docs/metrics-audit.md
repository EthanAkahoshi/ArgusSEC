# Metrics coverage audit (2026-11-09)

What the project measures, what it doesn't, and where each number lives. Status:

- **Measured:** a run file reproduces it.
- **Partial:** measured, but narrower than the metric's usual meaning, or measured only once.
- **Gap:** not measured.
- **N/A:** not applicable yet, with the reason.

"New" means added on 2026-11-09 by this audit. How to run each one is in `backend/evals/README.md`. The quotable numbers are in `docs/metrics-summary.md`.

## 1. Retrieval quality

| Metric | Status | Where |
|---|---|---|
| Recall@8 (found in the 8 slots) | Measured | 849-pair replay ablation (`metrics-summary.md` §1); reproduced on current code by `bench_retrieval` |
| Recall@1/3/5/10/20 | **New**, measured | `bench_retrieval`, `runs/retrieval-*.json` |
| MRR@8 | Measured | replay ablation, `bench_retrieval` |
| Precision@K, Hit rate@K, nDCG@K | **New**, measured | `bench_retrieval` |
| MAP | Not reported, on purpose | Each search/evidence pair has one target, so AP = reciprocal rank and MAP = MRR. Reporting both would double-count |
| Retrieval latency p50/p95/p99 | **New**, measured | `bench_retrieval`: vector DB time, BM25 time, and production end to end including the query embedding. Before this, only keyword-search median/max (72 → 91 ms, entry 13) |
| Passages retrieved | Measured | Fixed at 8 (`SEARCH_K`); `bench_retrieval` records the mean actually returned |
| Retrieval tokens | **New**, measured | `bench_retrieval`: `o200k_base` tokens of the production passages per search. Entry 5's "~2,900 / ~3,800 per search" has no saved run file behind it; this replaces it |
| Vector vs BM25 vs hybrid vs RRF | Measured | Replay ablation and dev agent runs (`metrics-summary.md` §1); `bench_retrieval` on current code |
| Reranking | N/A | No reranker is implemented |

**Gaps:**
- Retrieval is scored only on dev questions and dev agent logs. Held-out questions weren't used for retrieval tuning, and that should stay true.
- FinanceBench retrieval is only "evidence page retrieved/cited", on 14 or 28 questions.

## 2. Answer quality

| Metric | Status | Where |
|---|---|---|
| Answer accuracy (questions right on all 3 runs) | Measured | dev, held-out set 1, held-out set 2; `--summarize` now prints it with a 95% Wilson interval (**new**) |
| Accuracy by category | Partial | Only the gold `kind`: figure, narrative, compare, refusal. There are no tags for table vs prose, multi-year, or calculation, so those breakdowns can't be computed |
| Exact match | Partial | The scorer requires every expected figure (any accepted form) and term. That's stricter than containment, but it isn't string exact match. Exact match doesn't suit prose answers |
| Numerical calculation accuracy | Partial | No separate metric. The figure/compare kinds and FinanceBench's ratio questions cover it; the validator checks arithmetic, not input choice (entries 17, 19) |
| Citation correctness: right filing | Measured | "Right-source answers" in every run |
| Citation correctness: quote supports the sentence | Partial (once) | 67/76 (88%) on held-out answers, blind Claude grader, 8/8 decoys caught (entry 14). Never re-measured on current code |
| Citation coverage | Measured | "Answers with uncited figures" in every run |
| Unsupported claim rate | Partial (once) | 9/76 citations unsupported (entry 14) |
| Hallucination rate (defined rubric) | Partial | No standing rubric. The closest metrics: **confidently wrong** (answered, not flagged, wrong), and closed-book "invented figure" 12/28 (entry 21) |
| Faithfulness / groundedness | Partial | Same as quote support above, plus the validator's per-run rejection count (logged, not summarized) |
| Answer completeness | Gap | No metric. `insufficient_evidence` is recorded but not graded for completeness |
| Abstention accuracy | Measured | Refusal kind: 8/8 and 6/7 held-out questions; "wrongly refused" for the answerable side |
| Multi-document / cross-company | Measured | `compare` kind |
| Fiscal-year identification | Partial (once) | "Citations outside the answer key's years" 11/195 (entry 4). Not in the standard summary |

## 3. Software engineering and CI/CD

| Metric | Status | Value / where |
|---|---|---|
| Unit test count and pass rate | Measured | 279 passed, 0 failed (`uv run pytest`, 2026-11-09, 8.3 s with coverage) |
| Integration tests | Gap | All 279 are offline (fake model, fake config, no live database). No test runs SQL against Postgres, which is why `retrieval/queries.py` 69% and `retriever.py` 62% are the lowest covered files |
| Code coverage | **New**, measured | **93% line coverage** of `backend/app` (1,141 statements, 79 missed). The `coverage` dev dependency was added for this |
| Frontend tests | Gap | None (0 test files) |
| Frontend build time / bundle | Measured once | `npm run build` 22 s wall time under background load. JS 803 KB (236 KB gzip), CSS 42 KB (8.6 KB gzip) |
| CI success rate, build duration | N/A, gap | No CI pipeline (`.github/workflows` doesn't exist) |
| Deploy duration / success, image size | N/A | Not deployed and no Dockerfile. Phases 9–10 are not started (`docs/status.md`) |
| API error rate, uptime, incidents | N/A | No production traffic |

## 4. Experiment tracking and reproducibility

| Requirement | Status |
|---|---|
| Experiment ID + timestamp | Yes: the file name `<kind>-<UTC stamp>`; `started` in meta (**new**) |
| Commit SHA | Yes: short SHA + `+uncommitted` before; full SHA added (**new**) |
| Answering model | Yes |
| Embedding model and dimensions | **New** in meta |
| Retrieval config (top-K, candidate K, RRF k, quotas, BM25 k1/b) | **New** in meta |
| Prompt version | **New**: SHA-256 prefix of `instructions.md` |
| Hardware / environment | **New**: Python, OS, CPU count; free-text `--note` on the retrieval benchmark |
| Eval split, questions, trials | Yes |
| Dataset version | Partial: `gold.jsonl` is versioned by the commit. The corpus (25 filings, 4,365 chunks) is recorded by `bench_retrieval` from the database, not by agent runs |
| Chunk size / overlap | Partial: documented once in `data/README.md` (Docling HybridChunker, 512 `cl100k_base` tokens), not in run meta |
| Raw results | Yes: one JSON line per answer, with searches, citations, tokens and latency |
| Aggregates | Yes: `--summarize`, re-runnable on any old file |
| Confidence intervals | **New**: Wilson 95% on the headline metric and on recall |
| Cost | Partial: tokens per answer are recorded. Dollars aren't computed, because prices aren't in the repo |
| Dev / held-out separation | Yes: `split` field, frozen tags `locked-test-0ffcbfb` and `locked-test2-dc96e7c`, both held-out sets marked spent |
| Leakage prevention | Process, not code: documented rules in `evals/README.md` and `improvements.md`. Nothing stops a script from running `--split test` |
| Earlier results kept | Yes: 62+ run files committed, never overwritten |

## Gaps worth closing, in order of resume value

1. **A new held-out set run on the current code.** The current BM25 system has no held-out score of its own. This is paid, about 45 questions × 3 runs.
2. **A naive-RAG baseline on held-out questions** (vector-only top-k, no validator). The recruiter review (`resume-bullets.md` §1) calls this the single best addition. Closed-book exists only for FinanceBench.
3. **Re-grade citation support on current code**, with the same sampler and blind grader (entry 14 method). Free to build; grading is the cost.
4. **Deploy, then add CI** (pytest + build on push). That unlocks CI rate, build/deploy time and uptime. All four are N/A until then.
5. **Tag gold questions with table / multi-year / calculation** so accuracy can be broken down by those categories.
6. **Integration tests against a real Postgres**, for the SQL in `retrieval/queries.py`.
