# Evaluations: how to run and reproduce

Every number in `RESUME_METRICS.md` and `docs/metrics-summary.md` comes from a file in `evals/runs/`. This page says which command makes each kind of file, what it costs, and how to re-score it. Run everything from `backend/`.

## Rules

- **Never overwrite a run file.** Every script writes a new timestamped file, so earlier results stay.
- **Splits.** `dev` is for tuning. `test` and `test2` are held-out: run each one once, on a version tagged before the run. Both are already spent. A new held-out claim needs a new held-out set.
- **Record the conditions.** Every run file's first line is `{"meta": ...}`. From 2026-11-09 it also holds the commit SHA, embedding model, retrieval settings (`search_k`, `candidate_k`, `rrf_k`, per-year quota, fallback slots, BM25 k1/b), a hash of `instructions.md`, and Python, OS and CPU count. Older files only hold `code`, `model`, the split and counts.
- **Leakage.** Don't read held-out misses and then tune on them. If you do, the set is spent; say so in `docs/improvements.md`.

## Commands

| What | Command | Cost | Writes |
|---|---|---|---|
| Unit tests | `uv run pytest -q` | free | — |
| Test coverage | `uv run coverage run --source=app -m pytest -q` then `uv run coverage report` | free | `.coverage` (gitignored) |
| Answer-key check | `uv run python -m evals.check_gold` | free | — |
| Retrieval benchmark | `uv run python -m evals.bench_retrieval --note "<machine load etc.>"` | query embeddings only, cached after the first run | `runs/retrieval-<stamp>.json` |
| Retrieval on gold questions, quick | `uv run python -m evals.eval_retrieval` | embeddings | prints only |
| Full agent eval | `uv run python -m evals.eval_answers --split dev --runs 3 --yes` | **paid** (about 56 × 3 answers) | `runs/<split>-<stamp>.jsonl` and `_grading.csv` |
| Re-score any agent run | `uv run python -m evals.eval_answers --summarize runs/<file>.jsonl` | free | prints only |
| Citation support set | `uv run python -m evals.build_citation_set <key path outside the repo>` | free; grading is by hand or a blind grader | `citation_grading/sheet.csv` |
| FinanceBench preview | `uv run python -m evals.financebench --yes [--model gpt-5.4]` | paid, cents | `runs/financebench-preview-<stamp>.jsonl` |
| Compare FinanceBench runs (accuracy, latency, tokens, gained/lost) | `uv run python -m evals.compare_runs runs/<a>.jsonl runs/<b>.jsonl ...` | free | prints only |
| Closed-book baseline | `uv run python -m evals.financebench_closed_book --yes --model gpt-5.4 runs/<preview>.jsonl ...` | paid, cents | `runs/financebench-closedbook-<stamp>.jsonl` |

`--summarize` prints accuracy by question kind, **questions right on every run, with a 95% Wilson interval** (the headline metric), wrongly refused, confidently wrong, right-source answers, uncited figures, failures, latency and tokens.

## The retrieval benchmark

`bench_retrieval.py` scores four configurations on two fixed query sets, so results compare across commits:

- **Configurations:** `vector` (pgvector only), `bm25` (keyword BM25 only), `hybrid_rrf` (the two fused with RRF, no year balancing), and `production` (`retriever.search` itself, with 8 slots, year balancing and the previous-year fallback).
- **replay:** every search the agent logged in the five dev runs from 2026-11-08 (`040050` to `073636`), with the filters it passed. This is the same set behind the 849-pair ablation, so the numbers can be compared with it.
- **gold:** each dev question's own text, filtered to each evidence item's ticker and years.
- **Metrics:** Recall@1/3/5/8/10/20 with Wilson 95% intervals, Hit rate@K (share of searches where any expected passage was found), Precision@K, nDCG@K, MRR@8, and p50/p95/p99 latency. `production` is scored only up to K=8, because it returns 8 passages.
- **Not reported:** MAP is left out because each pair has one target, so it would equal MRR. The pairs aren't independent (one question is searched many times), so treat the intervals as a guide.
- **Passage tokens:** the `o200k_base` token count of the production passages per search. This is the passage text only, not the agent's formatting around it.

## Adding a result to the record

1. Run the command, then commit the run file. Run files are small and are the evidence.
2. Add an entry to `docs/improvements.md`: what changed, the baseline run, the new run, the split, and what didn't work.
3. If a headline number changed, update `docs/metrics-summary.md` and `RESUME_METRICS.md`. Only use numbers that a run file reproduces.
