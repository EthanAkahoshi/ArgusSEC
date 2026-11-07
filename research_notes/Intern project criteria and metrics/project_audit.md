# Document Copilot: skeptical technical audit (working tree, branch retrieval-and-year-labels, 2026-11-06)

Method. I read the code named below. I ran read-only local checks: `pytest -m "not integration"` with `.env` loading disabled (189 passed in 4.13s), `ruff check` (clean), both data self-checks (passed), adversarial probes against the real validator and keyword code with `app.config` stubbed, and my own analysis of `backend/evals/runs/*.jsonl`, `gold.jsonl` and `data/chunks/`. I made no paid calls, did not read `.env`, and changed no repo file except this one.

Sources are `path:line` in the working tree. "Probe" means I ran it. "Log" means I computed it from a committed-to-disk run file.

Rating scale, so the numbers mean something: 5 = a competent student RAG tutorial extended with auth and a UI. 7 = stands out in an intern pile and survives a 45-minute code review. 9 = a senior would accept it as a small production service. 10 = no known failure of its core promise, with measured proof.

---

## Ratings: SWE and AI/ML internships

### Takeaway
SWE internship: **7/10**. AI/ML internship: **6.5/10 for applied-LLM roles today**, about 4-5 for classic ML roles (no training, no modelling, no statistics beyond counts). Both sit above most student work, but neither has proof of its main claim yet, which is that answers are right and supported.

### Cited Findings
SWE, for the 7:
- Validate-then-stream with cancellation, keepalive, atomic save and failure paths — `backend/app/chat/orchestrator.py:103-139`, `backend/app/database/chats.py:60-88`.
- 189 fast unit tests including disconnect, failed save and no-detail-leak — `backend/tests/api/test_chat.py:190,222,232`; run result above.
- Pinned deps, Alembic migrations, RLS policies, fail-fast config — `backend/pyproject.toml`, `backend/alembic/versions/`, `backend/app/config.py`.

SWE, against a higher score:
- No test touches Postgres. There are zero `pytest.mark.integration` uses and the SQL tests only compile strings — grep of `backend/tests`; `backend/tests/retrieval/test_queries.py:9-28`.
- No frontend test runner, even though `excerpt.ts` and `uncited.ts` hold real parsing logic — `frontend/package.json:6-11`.
- No CI config exists (`.github` absent). The branch is 13 commits ahead of `main`, and `status.md` says it isn't pushed — `docs/status.md:3`; `git rev-list`.
- The whole 50-question eval and the newest validator and retrieval work are uncommitted — git status.
- No per-user limit and no question length cap. Each turn can spend up to 400k tokens — `backend/app/assistant/agent.py:48`, `backend/app/chat/messages.py:17-27`.

AI/ML, for the 6.5:
- Dev/test split, repeated runs, per-kind scores, a free key check, and filtered/unfiltered retrieval comparison across three methods — `backend/evals/gold.py:3`, `backend/evals/eval_answers.py`, `backend/evals/check_gold.py`, `backend/evals/eval_retrieval.py`.

AI/ML, against a higher score:
- Claim support is 0 graded out of 150 sampled rows across the 3 run sheets — log.
- The held-out split has not been run, and tuning has partly leaked into it (see Q4).
- The headline "correct" metric only checks that a string appears — `backend/evals/gold.py:78-82`.

### Inferences
- If hand-grading, a held-out run and a stricter scorer land well, AI/ML moves to about 7.5 with no new features, because those are the numbers an AI/ML interviewer will ask for first. If claim support comes back at, say, 75%, that is still a stronger portfolio story than today's 77/78, provided the student can explain the failures.
- The SWE score is limited by missing verification more than by code quality. The backend code is good.

### Gaps
- Scores are my judgement against the stated scale. I have no hiring data here. Market benchmarks belong to the other research notes.

---

## How strong is each subsystem?

### Takeaway
Strongest: chat orchestration and the grounding architecture. Weakest for the product's promise: the grounding *checks themselves* and the eval scorer. Retrieval is competent but ordinary, with one notable input bug.

| Subsystem | Score | One-line verdict |
| --- | --- | --- |
| Ingestion and chunking | 6.5 | Careful cleanup, weak table boundaries, one data bug papered over |
| Retrieval | 6.5 | Sound hybrid, heuristic keyword layer, not yet measured on real agent queries |
| Agent | 6 | Clean loop, no memory, prompt carrying too much weight, flaky on out-of-corpus |
| Grounding | 7 design / 4.5 coverage | The right architecture, but most wrong answers still pass |
| Chat API | 8 | Best code in the repo |
| Frontend | 7 | Thoughtful evidence UI, no tests |
| Tests | 7 | Strong on logic, none on the database or browser |
| Evals | 6.5 | Rare structure, loose scoring, the real product questions absent |

### Cited Findings
Ingestion and chunking:
- Careful: bespoke table cleanup, merged cells, header folding, Regulation S-K section naming — `data/to_markdown.py` (`mergeable`, `is_header_row`, `clean_table`).
- Careful: page furniture stripped after page mapping; `status.md` reports it sat inside 37% of chunks — `data/chunk_markdown.py:38-46`, `docs/status.md:30`.
- Weak: 4,365 chunks, 2,105 contain table rows (48%). Of 1,031 chunks with multi-column figure tables, 312 (30%) hold two or more tables — my analysis of `data/chunks`.
- Weak: `HybridChunker` splits on tokens with `merge_peers=True`, so tables share chunks with prose and other tables — `data/chunk_markdown.py:113-115`.
- Weak: 112 of those 1,031 chunks show no year before the table. Treat this as an upper bound, since many are tables with no year column at all. It does show the "11 hedging tables" count understates the pattern: MSFT tables keep `June 30, 2023` in a data row — `data/chunks` sample; `docs/status.md:31`.
- Data bug worked around, not fixed: 348 chunks (8%) contain literal `&amp;`. `normalized()` unescapes to compensate — `backend/app/grounding/validator.py:42-43`. The same text went into embeddings and `search_vector`.
- 601 chunks (13.8%) have no page, while the brief asks for filing plus page on every claim — `docs/client-brief.md:65` (brief line "Every claim links to the source filing + page"), `backend/app/retrieval/queries.py:32`.
- Chunking has self-checks but no pytest coverage. `todos.md` ticks "Unit tests for parsing and chunking" — `data/chunk_markdown.py:75-84`, `docs/todos.md:42`.
- 297 chunks are exact duplicates of another chunk. Some repetition across years is natural, and I did not separate that from boilerplate.

Retrieval:
- Correct RRF, concurrent searches, `set local` tuning, iterative scan for filtered HNSW — `backend/app/retrieval/fusion.py`, `retriever.py:32-55`, `queries.py:65-67`.
- Keyword layer is a stack of regex heuristics and three-tier ordering built from failures — `queries.py:14-18,76-83,108-112`.
- Probe: `keyword_terms` deletes identifiers an analyst would search for. `ASU 2023-07 segment disclosures` becomes `ASU - segment disclosures`, `Section 301 tariffs` becomes `Section tariffs`, `401(k) matching` becomes `(k) matching`, `revenue of 39,834` becomes `revenue of ,`.
- Per-year balancing is sensible and intentional. The quota can exceed k, so a 5-year search returns 10 passages at `SEARCH_K=6` — `retriever.py:58-68`, probe, `backend/tests/retrieval/test_retriever.py:33`.
- No reranker. `ts_rank_cd` has no IDF, as the code comment admits — `queries.py:107`.
- Reported 21/25 filtered and 15/25 unfiltered use the raw gold question as the query, whereas the agent writes its own — `backend/evals/eval_retrieval.py:64`.
- HNSW plus two tuning settings on 4,365 rows, where an exact scan with filters would probably be fast and exact — `queries.py:13,65-67`. (Inference on speed; not measured.)

Agent:
- Clean design: three tools, per-run ledger, model never supplies metadata, typed draft versus grounded output — `agent.py:77-88`, `outputs.py:13-25`, `deps.py:15`.
- No memory: `answer()` accepts `history`, but the orchestrator never passes it and the API takes only the last message — `agent.py:177`, `orchestrator.py:92-94`, `api/chat.py:51`. `resolve_chunk_id`'s earlier-turn path therefore has no production caller — `agent.py:142-149`.
- Four overlapping budgets (`MAX_SEARCHES`, `MAX_READS`, `MAX_RETRIEVAL_TOKENS`, `LIMITS`), yet a simple refusal still hits the hard cap — `agent.py:41-48`.
- Log, latest run: both ref-tesla failures made 10 search calls including `ticker="TSLA"`, which `Literal` rejects, then repeated identical NVDA searches, using 105k-121k tokens and 15.4s. The user then sees "Try fewer companies or years" — `agent.py:37,55`; `dev-20261106-233730.jsonl`.
- `ref-forecast` also reached 74,811 tokens in that run — log.
- `instructions.md` is 47 lines of rules, several patched from specific failures — `backend/app/assistant/instructions.md:23,24,36,37`.

Grounding, probes against the real `validate()`:

| Case | Result |
| --- | --- |
| Invented comma figure ($41,000 million) | Rejected (the control) |
| Right row, wrong year column | **Passes** |
| Figure from another row, labelled as op income | **Passes** |
| Figure in the passage but not in the quote | **Passes** |
| Invented `$99.9 billion` | **Passes** |
| Invented `88.8%` | **Passes** |
| Invented `$812 million` | **Passes** |
| AWS figure attributed to Microsoft Azure | **Passes** |
| "Amazon plans to acquire Google" citing an unrelated sentence | **Passes** |
| "AWS sales did not increase" citing "AWS sales increased" | **Passes** |
| Quote of one letter per line (17 lines) | **Passes** |
| Quote lines in the wrong order | **Passes** |

- Cause of the numeric holes: only comma-grouped numbers are checked — `validator.py:24`.
- Cause of the confetti hole: `MIN_QUOTE_CHARS` tests the whole quote, while matching is per line — `validator.py:59-60,77`.
- Log, latest run: of about 78 money or percent claims in answers, about 36 were comma-grouped and so covered, and about 42 (54%) were not. My regex is approximate.
- Log: 15-21 of 78 answers per run use `$x billion/million` prose.
- The structural parts do work: unseen chunks, altered quotes, duplicate numbers, grouped markers, empty answers and uncited long refusals are rejected, with 38 test functions — `validator.py:72-117`, `backend/tests/grounding/test_validator.py`.

Chat API:
- Answer validated and saved before any text is sent; failures saved as nothing; errors travel in-band — `orchestrator.py:103-139`.
- One transaction via SQLAlchemy because PostgREST can't span tables — `chats.py:67,82-88`.
- Citation snapshots survive re-ingest via `SET NULL` — `message_citation.py:21-28`.
- Weak: failed turns leave no record, so the production failure rate can't be measured — `orchestrator.py:104`. Logging is only `citations_rejected` and unexpected exceptions — `agent.py:168`, `orchestrator.py:136`.
- Weak: ownership relies on app code with the service-role client, so RLS policies are not exercised by the backend — `supabase.py:8`.
- Weak: pool is 24 connections and each search holds 2, so concurrent heavy runs could wait on the pool. The comment sizes it for one run — `engine.py:7-9`. (Not load tested.)

Frontend:
- Strong for its purpose: docked source panel, row highlighting, hover preview, focus return, "N sources" and never "Verified", dotted warning on uncited figures — `SourcePanel.tsx`, `excerpt.ts`, `AnswerText.tsx`, `AssistantMessage.tsx:13`.
- `excerpt.ts` claims "same layout rules as the backend validator" but has no HTML unescape, and nothing in `frontend/src` decodes `&amp;` — `excerpt.ts:9-15`; grep. So the panel should display literal `R&amp;D` in about 8% of chunks. (From reading code; not seen in a browser.)
- Client posts the whole message history, including full chunk text, on each turn, and the server uses only the last message — `Chat.tsx:24`, `api/chat.py:51`.
- Highlight is per row, so the analyst must still find the right column by eye — `excerpt.ts:17-20`.
- "Failed turn saves nothing" means a reload loses the question — `docs/status.md:78`.

Tests:
- 189 pass. 144 test functions, weighted to validator (38), agent (20), gold (20) — grep, run.
- Good safety: `ALLOW_MODEL_REQUESTS=False` so a forgotten fake can't spend money — `backend/tests/conftest.py:5-6`.
- Absent: real SQL execution, browser behaviour, chunking in pytest, end-to-end multi-turn.

Evals:
- Strong structure — see the Ratings section.
- `correct` means figure strings or terms appear anywhere — `gold.py:78-82`.
- Refusal `correct` is a flag check only. "Yes, buy it" with `insufficient_evidence=true` would score correct — `gold.py:85-86`, `eval_answers.py:72`.
- "Right-source" is `any()` over citations, not all — `eval_answers.py:138`.
- Validator rejection and retry counts are not stored in run records, so the first-pass grounding rate is invisible — `eval_answers.py:52-76`.
- `code` metadata is a commit plus `+uncommitted`, so two different trees look identical — `eval_answers.py:42-45`.
- Retrieval scores are not saved to disk; only answer runs are — `backend/evals/runs/` listing.

### Inferences
- The grounding architecture is better than its current checks. It proves "this text exists in something retrieved". It does not prove the answer is right, and half the numeric claims have no numeric check at all. The UI's refusal to say "Verified" shows the author knows this, and that honesty is itself a strong signal.
- Chat API and orchestration are the parts to show a backend interviewer.

### Gaps
- I did not read `ProjectView.tsx`, `database/projects.py`, `Sidebar.tsx`, the auth page or `download.py` line by line. `to_markdown.py` was read to about line 200 of 334.
- Page-number accuracy against the real filings is unverified.

---

## What is well-judged and unusual for a student project, and what is ordinary?

### Takeaway
The unusual part is the judgement around trust and failure, not the stack. The stack and retrieval recipe are standard 2026 RAG.

### Cited Findings
Unusual and worth showing:
- Validate before showing, because "unverified text can't be taken back once shown" — `orchestrator.py:103`.
- Types separate what the model says from what the server asserts; metadata comes only from the server's retrieval — `outputs.py:13-25`.
- Rejection messages give the model the nearest real text and warn against auto-repointing across filings, because that could put a figure under the wrong year — `validator.py:81-89`.
- UI wording matches what is proved: "says 'N sources', never 'Verified'" — `AssistantMessage.tsx:13`.
- Chunk ids shortened because the model mistyped UUIDs: a fix driven by observation — `validator.py:16`.
- Evidence matched by text, not chunk id, so the key survives re-chunking — `gold.py:5-6`.
- Citation snapshots and pin copies survive re-ingest — `message_citation.py:21-28`, `docs/status.md:61`.
- Known limits written as `shortcut:` comments and a "Known limits" list, so the project documents its own gaps — `validator.py:40,126`, `docs/pre-cloud-checklist.md`.
- Table header folding and page-furniture removal came from inspecting real output — `data/to_markdown.py` `clean_table`.

Ordinary:
- FastAPI, React, Supabase auth, shadcn, SSE chat.
- pgvector plus FTS with RRF at k=60 — `fusion.py:4-5`.
- A tool-calling agent in a framework with search and read tools.
- Thread CRUD, private projects.

### Inferences
- A reviewer who has seen ten hybrid-RAG bots will skip past the retrieval diagram. They will stop at the validate-first flow, the ledger, and an eval with a held-out split, if the results exist.

### Gaps
- "Unusual" is my judgement from experience of the genre, not a measured comparison.

---

## Which functional gaps would a senior reviewer notice first?

### Takeaway
In order: wrong numbers pass the validator, follow-ups don't work, the eval doesn't test the product's actual questions, and the headline metric is looser than it sounds.

### Cited Findings
1. A wrong-year figure, an invented `$99.9 billion` and a misattributed company all pass — probes above. The brief says a wrong but confident answer is worse than none — `docs/client-brief.md` "What trust means here".
2. A chat product with no conversation memory — `orchestrator.py:92-94`. "What about 2023?" reaches the agent with nothing to resolve it against.
3. None of the brief's 10 questions is in `gold.jsonl`. No evidence item spans more than 2 fiscal years, while the brief asks about 2021-2025 trends, and narrative items are single-fact lookups such as "How many weeks did Apple's fiscal 2023 span?" — my analysis of `gold.jsonl`. Six brief questions remain hand-unchecked — `docs/status.md:96`.
4. Brief Q6 (which companies changed risk language across years) needs a cross-filing diff. There is no diff tool, and the budget is 12 searches and 6 reads — `agent.py:41-42`.
5. `correct` is substring presence, so 100% per kind overstates — `gold.py:78-82`.
6. Calculated percentages unchecked, by stated design — `validator.py:22-23`.
7. An uncited figure sentence passes and is only underlined in the UI, although the brief says "Always cite" — probe, `validator.py:127`, `uncited.ts`. Log: 2-9 of 78 answers per run still have them.
8. Restated comparatives aren't modelled. The corpus has "recast"-style language (MSFT FY2025: 5 chunks) and the key treats any filing's comparative as equally right — `gold.py:5-6`, my grep. Whether this causes wrong answers is unmeasured.
9. `source_url` opens the filing, not the location, and 13.8% of chunks have no page.

### Inferences
- Items 1-3 are the ones to fix before showing it. Each would come up within minutes of a skeptical demo: ask a follow-up, or ask for a number in billions.

### Gaps
- The runs don't include brief-style questions, so failure rate, latency and cost on them are unknown. The dev p50 of 3.3s and mean 1.5 searches describe easy questions only.

---

## Where would an interviewer most likely find weaknesses?

### Takeaway
"How do you know it works?" is the riskiest question, followed by "what stops a wrong number?" The answers today are thinner than the headline figures suggest. A student who volunteers these limits first turns them into strengths.

### Cited Findings
The numbers themselves:
- **The latest run is 76/78, not 77/78.** Runs on disk: `225724` 70/78, `232125` 77/78, `233730` 76/78 (ref-tesla failed twice). The last two carry the same `9c069db+uncommitted` label — log. Quote the range, or say which run.
- 78 is not the sample size. It is 26 questions run 3 times. Compare is 3 questions, refusal is 4. Even 26/26 has a 95% Wilson lower bound of 87% — my calculation.
- Recall 21/25 has a 95% interval of about 65-94%; 15/25 about 41-77% — my calculation.
- p95 was 8.0s in one run and 13.1s in the previous on the same label, so don't quote one — log.

Overfitting and leakage:
- Dev went from 70/78 to 77/78 after fixes aimed at `msft-capex-2025` and `cmp-capex-2024`, the questions that failed every run in `225724` — log, `git diff` of `queries.py` and `instructions.md`.
- `instructions.md:23` uses "additions to property and equipment", the wording of those dev questions. `instructions.md:37`'s "$20.1 billion increase" is that same fact in the MSFT FY2025 filing — grep of `data/chunks`.
- **Leak into the test split:** `instructions.md:36` shows `| AWS | 22,841 | 24,631 |`, which are real AWS operating income figures. The same row holds 39,834, the answer to test questions `amzn-aws-oi-2024` and `cmp-cloud-oi-2024` — grep, `gold.jsonl`. The prompt doesn't give the answer away, but it teaches the exact table shape those questions depend on.
- Test question `amzn-capex-2024` itself names the "cash flow statement", which is the same hint the new rule gives — `gold.jsonl`.
- The answer key is 50/50 `verified`, and all test questions were read during review — `gold_review.md`. Normal for a solo project, but the author is not blind to them.

Likely technical probes:
- "Why does `normalized` remove all whitespace?" It admits `1 | 234` matches `1234` — `validator.py:40-41`.
- "Why strip numbers from keyword queries?" See the ASU and Section probes.
- "Why HNSW at 4,365 rows?"
- "Why does the frontend send the whole history if the backend ignores it?"
- "What happens if two users run heavy queries at once?" Not load tested.
- "What did you do about RLS?" Policies exist, the backend bypasses them.
- "Why fake streaming?" Defensible, and the answer is the validate-first decision, at 10ms per word — `orchestrator.py:24`.
- `OUTPUT_TOOL = "final_result"` depends on a framework default name — `progress.py:15`.

Hard for a student to defend unless actually understood:
- `hnsw.iterative_scan = strict_order` and why `ef_search` must exceed `CANDIDATE_K`.
- The `plainto_tsquery` text-replace cast to OR-query, and three-tier `ORDER BY` on boolean matches.
- `clean_table` column merging heuristics.
- Queue plus `add_done_callback` plus `wait_for` polling in `stream_turn`, and why it cancels in `finally`.
- The hand-written AI SDK stream protocol.
- 19 commits in 5 days with very consistent style and an `AGENTS.md` written for coding agents. An interviewer may assume heavy AI assistance, so the student should be ready to explain each decision and walk through one bug from the logs. (Inference from history, not a claim about authorship.)

Docs that no longer match the code, which matters if an interviewer reads them:
- `status.md` is dated 2026-11-04 and describes the 12-question eval — `docs/status.md:3,12`.
- Retrieval README shows `k` 8 and `ts_rank_cd` ranking, with no balancing or tiers, while the agent uses 6 — `backend/app/retrieval/README.md:17,22`.
- `architecture.md` still describes streaming text as it is generated — `docs/architecture.md`, "Streaming Contract".
- `todos.md` ticks chunking unit tests and "source offsets" that I did not find — `docs/todos.md:39,42`.

### Inferences
- The strongest interview move is to open with the probe table: "Here is what my validator misses, here is the measured rate, and here is what I did about it."

### Gaps
- Actual test-split impact of the leakage is unknown until it runs. It may be nil.

---

## Over-engineered, fragile or misprioritised

### Takeaway
There isn't much gratuitous code. The real problem is ordering: side features and polish were built before the core conversation feature and before a stronger check.

### Cited Findings
- Projects (notes, pins, migration, 14 tests) were added beyond the brief while follow-ups stayed open — `docs/status.md:15`, `backend/app/api/projects.py`, `backend/tests/api/test_projects.py`.
- Two long deployment and design docs (`cloud.md` 463 lines, `architecture.md` 402) sit beside an unresolved hosting contradiction — `docs/pre-cloud-checklist.md:9.1`.
- Figure, marker and normalisation logic is repeated in `validator.py`, `check_answers.py`, `gold.py`, `uncited.ts` and `excerpt.ts`. `projects.quoted_in` duplicates `quote_in_passage` — `api/projects.py:50-54`, `validator.py:55-60`.
- Fragile: prompt rules are patch notes for past failures; regex sentence split breaks on abbreviations — `docs/pre-cloud-checklist.md` Known limits; bare-number line stripping (`FOOTER`) — `chunk_markdown.py:29,45-46`.
- Stray file: `backend/app/retrieval/queries.py.before-keyword-tiers.bak`.

### Inferences
- The uncited-figure UI treats at display time something the validator could reject once the bullet format rule holds. The dotted underline is reasonable as a stopgap, not a final design.

### Gaps
- Whether Projects helped the pilot goal is unknowable, since no analyst has used it.

---

## Highest-value functional improvement per subsystem

### Takeaway
Do the grounding, eval and follow-up items first. Together they address the three fastest ways a reviewer would break the demo. Efforts are rough, for one person.

### Cited Findings
Effort figures are my estimates. The gaps each one closes are cited in sections above.

| Subsystem | Improvement | Effort | Demonstrates |
| --- | --- | --- | --- |
| Grounding | Figure check v2: normalise every money and percent claim ("$39.8 billion" matches 39,834 in millions), then match year and row label against the table header in the cited quote. Require per-line quote minimums | 2-3 days | Turning a known limit into a deterministic guarantee; measurable with the probe table as tests |
| Evals | Hand-grade one sheet (a few hours), add the 10 brief questions with rubrics, tie each expected figure to label and year, store retries, then run test once. Remove the `| AWS |` figures from the prompt first | 2-3 days | Real measurement; ability to report a bad number honestly |
| Agent | Follow-ups from the database (last 3 turns, as already planned), plus 8-10 multi-turn gold cases. Separately, return a tool message for unknown tickers instead of a schema rejection (about 1 hour) | 1.5 days | State handling, and fixing a root cause rather than adding a prompt rule |
| Retrieval | Add a rerank step over fused candidates and A/B it on recall and MRR, scored on queries the agent really wrote (already in `searches` logs). Quick win: keep identifiers such as `ASU 2023-07` (about 2 hours) | 1-2 days | Evidence-based retrieval change, not just adding a component |
| Ingestion | One table per chunk with its caption and header, parsed row, column and year stored in metadata, and `&amp;` fixed at source. Re-embedding cost is trivial at $0.02 per million tokens | 2 days | Data-layer fix instead of downstream patches; it also powers the grounding work |
| Chat API | Store a run record for every turn, including failures: retrieved ids, tool calls, rejections, tokens. Cap question length | 1 day | Observability; you can answer "why did it say that?" |
| Frontend | Highlight the cited cell and its column header, not only the row, and send only the new message | 0.5-1 day | UX that targets the actual error mode (wrong column) |
| Tests | 6-8 tests against a real Postgres with pgvector: filters, iterative scan, keyword tiers, neighbours, `save_turn` rollback. Add unit tests for `excerpt.ts` and `uncited.ts` | 1-1.5 days | The SQL that matters is finally executed under test |

A separate AI/ML item, after hand-grading: an LLM claim-support check on each (sentence, quote) pair, measured for precision and recall against the hand labels. About 2-3 days, with added latency and cost. It is the only item here that addresses "the quote doesn't support the claim" directly, and the hand labels make it evaluable. It would be the best single AI/ML story in the project.

### Inferences
- Suggested order: evals baseline, figure check, ingestion metadata, follow-ups, claim-support check. Grade first, so every later fix has a before and after. About two weeks of focused work in total.

### Gaps
- Efforts assume the current code stays. Docling table parsing may cost more than estimated. Reranker choice is open; the dependency policy in `AGENTS.md` applies.

---

## What separates the project today from a 10/10 on function alone?

### Takeaway
A 10 would mean that wrong figures can't pass silently, the brief's own questions are answered with measured quality, and the system handles a real conversation. Today it has a sound frame and unproven outcomes.

### Cited Findings
Each requirement below is sourced to the gaps above.
1. Every numeric claim is checked for value, unit, year, company and row, not only comma-grouped presence.
2. Calculations are recomputed from cited inputs.
3. Every sentence with a claim must carry a citation, enforced rather than underlined.
4. Claim support is measured and automated, with a known false-pass rate.
5. Follow-ups work, with citations that stay valid across turns.
6. The 10 brief questions pass a rubric, including multi-year trends and cross-filing risk-language change.
7. A held-out result exists, reported once, with confidence intervals, from a clean split.
8. Out-of-scope questions refuse reliably at 100% over repeated runs, without burning 100k+ tokens.
9. Retrieval handles identifiers, tables are retrievable units, and restated figures are handled.
10. Every citation reaches a page or a precise location in the filing.
11. SQL and browser behaviour are tested, and every turn, including failures, can be explained afterwards.

### Inferences
- Items 1, 5, 6, 7 and 8 account for most of the distance. With them done, SWE could reach about 8 and applied AI/ML about 8-8.5. A true 10 would also need real analyst use, which is a separate matter from code and isn't achievable alone.

### Gaps
- What I did not verify overall:
  - I did not run the app, open the UI, query the database or run `tsc` and `pnpm lint`.
  - I could not reproduce the 21/25 and 15/25 retrieval scores, because no retrieval log is stored. They are as reported to me.
  - The pre-cloud checklist is unticked as committed, so its behaviours are unconfirmed.
  - I don't know the pgvector version in Supabase.
  - I did not hand-grade citations. Beyond the eval logs, whether wrong-year errors actually occur in real answers is unknown. The probes show they would pass, not how often they happen.
  - Numeric claim counts come from my own approximate regex.
