# Metrics summary

Every measured number for the 10-K assistant in one place, with the run file behind each. `docs/improvements.md` is the full history; this file collects its numbers plus the retrieval ablation run on 2026-11-08. All run files are in `backend/evals/runs/` unless a branch is named.

Definitions (from `evals.eval_answers --summarize`, so every row uses the same scorer):

- **Questions correct on all 3 runs:** each question is asked 3 times; it counts only if all 3 are correct.
- **Runs correct:** out of questions × 3.
- **Confidently wrong:** answerable questions that were answered, not refused, and still missing the expected figures or terms.
- **Right-source answers:** answered, answerable runs with at least one citation from a filing the answer key names.
- **Uncited figures:** answers with a sentence that has a figure but no citation.
- **Failures:** runs that ended without an answer (validator retry limit or request limit).
- **Replay found / MRR:** offline, no language model. Every search the agent logged in 5 dev run files is replayed through retrieval, and each expected passage is looked up in the 8 passages returned. MRR is the mean of 1/rank over (search, expected passage) pairs, 0 when missed.

## 1. Retrieval ablation

What each retrieval component contributes, measured two ways: an offline replay of 774 logged agent searches (849 search/expected-passage pairs, no language model), and a full agent dev run per configuration (56 dev questions × 3 runs, gpt-5.4-mini). Everything else (agent, instructions, validator, 8 slots, RRF_K 10, year balancing, previous-year fallback) is the same in every row. Single-list rows pass their one list through the same fusion and k/balanced logic, so the list order is kept.

| Config | Replay found (top 8) | Replay MRR | Questions correct on all 3 runs | Runs correct | Confidently wrong | Right-source answers | Uncited figures | Failures | Latency p50 / p95 | Input tokens, median / mean |
|---|---|---|---|---|---|---|---|---|---|---|
| Vector only | 761/849 (89.6%) | 0.653 | 53/56 | 164/168 | 3/141 | 135/141 | 7/168 | 0 | 2.8s / 7.3s | 7,662 / 12,765 |
| Keyword only (BM25 A) | 791/849 (93.2%) | 0.700 | 53/56 | 162/168 | 5/141 | 136/141 | 5/168 | 0 | 2.4s / 5.8s | 7,671 / 11,217 |
| Hybrid, `ts_rank_cd` keyword (pre-BM25) | 836/849 (98.5%) | 0.730 | 56/56; 54/56 | 168/168; 166/168 | 0/141; 2/141 | 139/141; 137/141 | 2/168; 9/168 | 0; 0 | 2.5s / 6.0s; 2.4s / 5.9s | 7,666 / 11,226; 7,661 / 11,927 |
| **Hybrid, BM25 A keyword (current)** | **842/849 (99.2%)** | **0.751** | **56/56** | **168/168** | **0/141** | **141/141** | 7/168 | 0 | 2.4s / 5.8s | 7,630 / 10,253 |

- **Sources.**
  - Replay: `backend/evals/scratch/replay_ablation.py` and `replay_ablation_output.txt` on branch `ablation-replay` (commit `044333d`, run at code `75272e0`, the last commit with both keyword rankings). Same searches, metrics and logic as `replay_bm25.py`, over dev runs `dev-20261108-040050`, `-065626`, `-071244`, `-072726`, `-073636`. Run-level found (expected passage found by any search in a run): vector 751/825, keyword 770/825, hybrid `ts_rank_cd` 821/825, hybrid BM25 824/825.
  - Vector only: `dev-20261109-002714`, code `1e3b0a9`, branch `ablation-vector-only` (run files committed in `ce9f645`).
  - Keyword only: `dev-20261109-003749`, code `3d1b8e2`, branch `ablation-keyword-only` (run files committed in `6277515`). The embedding call is skipped entirely.
  - Hybrid `ts_rank_cd`: `dev-20261108-072726` and `dev-20261108-073636` (two runs on the same code, `dc96e7c`), shown as "first; second".
  - Hybrid BM25 A: `dev-20261108-235034`, code `94ec744`.
  - Every dev column except median tokens comes from `evals.eval_answers --summarize`; median input tokens and questions-on-all-3 were computed from the same jsonl files.
  - Both ablation branches are branched from `prior-year-fallback` (`735d01e`) and left unmerged.
- **pytest on the ablation branches:** 250 passed, 0 failed on both. No unit test exercises `hybrid_ids` directly.
- **Replay passages lost against the current system:** vector only lost 81 pairs (most in `msft-capex-2025` 16, `cmp-capex-2024` 12, `googl-employees-2024` 12, `googl-useful-life` 11, `cmp-nvda-gaming` 10, `nvda-split-2021` 10). Keyword only lost 56 (most in `cmp-googl-cloud` 27, `cmp-nvda-gaming` 16) and gained 5. Hybrid `ts_rank_cd` lost 7 and gained 1.
- **Agent-run misses:**
  - Vector only: `googl-useful-life` (2 runs), `msft-capex-2025` (1), `googl-other-bets-2023` (1).
  - Keyword only: `cmp-googl-cloud` (3 runs), `aapl-buyback-2024` (2), `nvda-employees-2025` (1). Compare questions 21/24 against 24/24 for both hybrids.
  - Hybrid `ts_rank_cd`, second run: `aapl-buyback-2024`, `cmp-googl-cloud`. Current hybrid BM25 A: none.
- **Reading the dev rows:** both single-retriever runs land at 53/56. That is 3 questions and 4–6 runs below the current system, just outside the ±3-run noise floor. The replay gap is larger and holds on fixed queries: hybrid finds 51 more passages than keyword only and 81 more than vector only. Keyword-only latency matches hybrid, because hybrid already runs the embedding concurrently with keyword search.

- **Re-executed on current code** (`retrieval-20261109-185245`, `evals.bench_retrieval`):
  - The same 849 pairs give hybrid production 842/849 and vector only 761/849, identical to the table above. BM25 only gives 789/849, against 791 above.
  - The run adds Recall@1–20, nDCG, Precision, Hit rate and latency percentiles. The full table is in that run's results file.

## 2. Every measured change

Numbered as in `docs/improvements.md`. **Split** says where the number comes from: *dev* questions were looked at while fixing, so dev numbers are tuned on; *held-out* questions were run once on a frozen version. **Status**: kept, rejected, or analysis only.

### 2a. Answer-level changes (full agent runs, 3 runs per question)

| # | Change | Status | Split | Before → after | Run files (before → after) |
|---|---|---|---|---|---|
| 1 | Year-balanced retrieval, exact-phrase-first keyword ranking, table total/change instruction, per-sentence citations, billions/percent checks in the validator | kept | dev, 26 questions (tuned on) | Runs correct 70/78 (90%) → 75/78 (96%); between them, 4 runs scored 76–78/78. Questions correct on all 3: 23/26 → 23/26 (in-between runs 24–26/26). Wrongly refused 5/66 → 0/66. Right-source 60/66 → 66/66. Uncited figures 9/76 (12%) → 2/76 (3%), low of 1/77. Latency p50/p95 3.7s/10.8s → 2.8s/7.3s. Mean input tokens 12,310 → 10,702. Failures 2 → 2 | `dev-20261106-225724` (`b8a0ede`) → `dev-20261107-043913` (`4b9653c`); in between `dev-20261106-232125`, `dev-20261106-233730`, `dev-20261107-024720`, `dev-20261107-032916` |
| 4 | Neighbor-year retrieval (±1 year, 1 slot cap) | **rejected** | dev (tuned on) | Questions on all 3: 54/56 → 51/56. Runs 166/168 → 161/168. Failures 0 → 3. Mean input tokens 10,563 → 14,618 (+38%); median 6,332 → 7,968. Latency p50/p95 2.4s/6.8s → 3.2s/9.9s | `dev-20261108-004931` → `dev-20261108-021000` |
| 5 | Search slots 6 → 8 | kept | dev (tuned on) | Questions on all 3: 54/56 → 52/56 (within noise). Runs 166/168 → 164/168. Wrongly refused 2/141 → 0/141. Right-source 137/141 → 139/141. Median input tokens 6,332 → 7,355 (+16%); mean 10,563 → 13,644. p50/p95 2.4s/6.8s → 2.6s/7.2s | `dev-20261108-004931` → `dev-20261108-024735` |
| 6 | Figure-labeling instruction + new "confidently wrong" metric | kept | dev (tuned on) | Confidently wrong 2/141 → 1/141. Questions on all 3: 52/56 → 54/56 (within noise). Runs 164/168 → 166/168. Median tokens 7,355 → 7,457 (flat). p95 7.2s → 4.9s | `dev-20261108-024735` → `dev-20261108-035228` |
| 8 | Previous-year fallback on a repeat search (2-slot cap) | kept (neutral on dev) | dev (tuned on) | Questions on all 3: 54/56 → 52/56; runs 166/168 → 163/168. 4 of 5 misses had no repeat search, so ran identical code. Median tokens 7,457 → 7,464 (flat). Mechanism check: on `googl-layoff` (a held-out question, diagnostic only) the answer passage went from never returned to rank 1–3 on the repeat search. This pair of runs is the source of the ±3-run noise floor | `dev-20261108-035228` → `dev-20261108-040050` |
| 9 | Round 1: change answers need both values; don't flag unasked detail; clear refusals for years outside FY2021–25; one dev question reworded | kept | dev (tuned on) | Questions on all 3: 52/56 → 52/56. Runs 163/168 → 164/168. All targeted questions fixed (`cmp-googl-cloud`, `nvda-arm`, `ref-future-year`, `ref-forecast`, `ref-amzn-capex-2027` 3/3); 4 other questions missed once each | `dev-20261108-040050` → `dev-20261108-065626` (`3ed7037`) |
| 10 | Round 2: RRF_K 60 → 10, actionable validator retry messages, "passages don't show it" wording, alternative correct figures in one answer key | kept | dev (tuned on) | Questions on all 3: 52/56 → 53/56. Runs 164/168 → 165/168. Confidently wrong 2/140 → 0/140. Right-source 134/140 → 138/140 | `dev-20261108-065626` → `dev-20261108-071244` (`284ef44`) |
| 11 | Round 3: citation-marker formats normalized, rejected drafts logged, trimmed refusals on last retry, years kept in keyword terms without a year filter | kept | dev (tuned on) | Questions on all 3: 53/56 → 56/56, then 54/56 on the same code. Runs 165/168 → 168/168, then 166/168. Failures 2 → 0, then 0. Mean tokens 11,808 → 11,226, then 11,927 | `dev-20261108-071244` → `dev-20261108-072726`, `dev-20261108-073636` (`dc96e7c`) |
| 9–11 | Rounds 1–3 together | kept | dev (tuned on) | Questions on all 3: 52/56 (93%) → 54–56/56 (96–100%). Failures 1–2 per run → 0 in two runs in a row | `dev-20261108-040050` → `dev-20261108-072726`, `dev-20261108-073636` |
| 12 | Second held-out set on the post-push version | measured once | **held-out** (test2) | 40/45 (88.9%) questions on all 3 runs vs 49/54 (90.7%) on held-out set 1 for the pre-push version: no held-out gain from rounds 1–3 (one question apart, different questions) | `test-20261108-010804` (`0ffcbfb`) vs `test2-20261108-083950` (app code `dc96e7c`) |
| 13 | BM25 version A replaces `ts_rank_cd` in keyword search | adopted by user decision after **failing** the pre-registered replay gate (one passage lost) | dev (tuned on) | Questions on all 3: 56/56 and 54/56 → 56/56. Runs 168 and 166/168 → 168/168. Right-source 139 and 137/141 → 141/141. Median input tokens 7,666 and 7,661 → 7,630 (−0.4%); mean 11,226 and 11,927 → 10,253. Accuracy change is within noise | `dev-20261108-072726`, `dev-20261108-073636` → `dev-20261108-235034` (`94ec744`) |
| 14 | Citation support, graded blind with planted decoys | measured once | **held-out** answers | 67/76 (88%) sampled real citations fully support their sentence (37/41 test, 30/35 test2); 8/8 planted unsupported decoys caught. Graded by a Claude agent, not by hand | `backend/evals/citation_grading/sheet_graded_claude.csv`, sampled from `test-20261108-010804`, `test2-20261108-083950` |

### 2b. Retrieval-only changes (offline replay, no language model)

| # | Change | Status | Measured on | Before → after |
|---|---|---|---|---|
| 4 | Neighbor years ±1, 1 of 6 slots (retrieval analysis before the agent run) | **rejected** (agent run above) | dev questions, 6 slots | Same-year recall 49/55 → 49/55; synthetic wrong-year recall 37/55 → 47/55; MRR on normal searches 0.72 → 0.61. Uncapped variant gave neighbor years 53% of slots and cut same-year recall to 46/55 |
| 5 | Search slots 6 → 8 | kept | agent's own logged queries, locked dev run | Expected passages found 158/165 (96%) → 164/165 (99%); 165/165 at 10 slots. Passage tokens per search ~2,900 → ~3,800 |
| 10 | RRF_K 60 → 10 | kept | 424 logged dev searches, 341 pairs | Found 326/341 → 333/341 (+7, 0 lost); MRR 0.701 → 0.721. K=15: 330, 0.704; K=8: 333, 0.722. Rejected alternative (reserve each list's top 1–3): MRR 0.68 |
| 11 | Keep years in keyword terms when no year filter is set | kept | 512 logged dev pairs | Found 499 → 501, 0 lost; MRR 0.7235 → 0.7242. Rejected variant (boost passages containing the year): 503, tuned on one question |
| 13 | BM25 A (phrase/all-words tiers, then BM25) vs `ts_rank_cd` | adopted (see 2a) | 774 logged searches (316 unique), 849 pairs, 5 dev runs | Found 836/849 → 842/849 (+7, −1); MRR 0.730 → 0.752. Version B (BM25 alone, **rejected**): 838/849 (+9, −7), MRR 0.759. Keyword search ms median 72 → 91 |

### 2c. Analysis only (no before → after)

- **3:** root cause of 2 of 5 held-out-set-1 misses plus 1 dev miss: year-filtered searches skipped the earlier filing. Those failed runs used 32k–55k input tokens against a 6.4k median (5–9×). Source: `test-20261108-010804`.
- **7:** the Microsoft capex cash flow row ranked 20th in vector search and 3rd in keyword search, and fused to 5th of 6.
- **13 (finding):** "additions" appears in 1,334 of 4,365 chunks, more than "property" (685) or "equipment" (465), so BM25's rare-word weighting can't fix entry 7's case.

## 3. Headline held-out numbers

Two held-out sets, each run exactly once on a version frozen beforehand. Both are now spent.

| Metric | Held-out set 1 | Held-out set 2 |
|---|---|---|
| Run file | `test-20261108-010804` | `test2-20261108-083950` |
| Code | `0ffcbfb` (tag `locked-test-0ffcbfb`) | app code `dc96e7c` (tag `locked-test2-dc96e7c`) |
| Questions correct on all 3 runs | **49/54 (90.7%)** | **40/45 (88.9%)** |
| Runs correct | 153/162 (94%) | 129/135 (96%) |
| Refusal questions (out-of-scope, advice) | 8/8 questions, 24/24 runs | 6/7 questions, 20/21 runs (1 validator failure, nothing wrong shown) |
| Wrongly refused | 5/138 | 1/114 |
| Confidently wrong | 3/137 | 4/114 |
| Right-source answers | 120/137 (88%) | 106/114 (93%) |
| Answers with uncited figures | 7/161 (4%) | 5/134 (4%) |
| Failures | 1 | 1 |
| Latency p50 / p95 | 2.5s / 7.7s | 2.4s / 7.9s |
| Input tokens per answer, median / mean | 6,405 / 13,632 | 7,702 / 15,154 |
| Output tokens per answer, mean | 212 | 222 |

- **Citation support (entry 14):** 67/76 (88%) sampled real citations from both held-out runs fully support their sentence (37/41 set 1, 30/35 set 2). The blind grader caught **8/8** planted unsupported decoys. Graded by a Claude agent, not by hand.
- **Eval set:** 110 questions over 25 10-K filings (5 companies, FY2021–2025), split 56 dev / 54 held-out set 1; held-out set 2 is 45 further questions. Answer keys checked against filing text by `check_gold`.
- **Model:** gpt-5.4-mini for answers, text-embedding-3-small for retrieval.
- **Noise floor:** two dev runs that ran identical code for 163 of 168 answers scored 166 and 163 (`dev-20261108-035228`, `dev-20261108-040050`), and identical code scored 168 and 166 (`dev-20261108-072726`, `dev-20261108-073636`). Differences of about **±3 runs of 168** (2%) on dev are not real.
- The current system (BM25 A, entry 13) has no held-out score of its own; both held-out sets were spent before it.

## 4. Caveats

- **Dev is tuned on.** Every dev fix was chosen while reading dev misses. Dev numbers show a fix worked on dev, not accuracy on unseen questions.
- **Dev is saturated.** The current system and its predecessor score 54–56 of 56 on dev, so most dev changes since entry 5 sit inside the ±3-run noise band. Ties at 56/56 can't rank versions.
- **The dev gains didn't carry over to held-out.** Rounds 1–3 took dev from 52/56 to 54–56/56, but held-out went 49/54 (90.7%) → 40/45 (88.9%), on different question sets.
- **The ablation runs are dev runs**, single runs of 3 × 56 questions each, so they show what each retrieval component contributes on tuned-on questions, not held-out accuracy. The agent and its instructions were tuned with hybrid retrieval in place, which favours the hybrid rows.
- **Single runs.** Each row above is one run file except where two are named. Held-out sets were run once by design.
- **Replay numbers** use the agent's logged queries from hybrid runs. A vector-only or keyword-only agent might have searched differently, so the replay rows show retrieval quality on fixed queries, not end-to-end behaviour.
- **Older figures are not on the same eval:** entry 1 used 26 dev questions (78 runs), later entries 56 (168 runs).
- **Replay MRR for the current system** reads 0.751 in the ablation replay and 0.752 in the original BM25 replay, on the same searches; the found counts match exactly (842/849). The small MRR difference is likely tie order among equal BM25 scores between the two runs.
- **Citation support** was graded by a Claude agent on a sample of one citation per question, with a strict per-citation rule.
