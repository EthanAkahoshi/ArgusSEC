# Private PDF uploads: plan (v3)

Users upload PDFs that only they can see. The public SEC corpus (AAPL, AMZN, GOOGL, MSFT, NVDA 10-Ks) stays shared.

This plan came out of a three-architect design review on 2026-11-08. Architect A covered data isolation and security, B covered ingest and runtime, and C covered the API, the agent, the UI and scope. Each wrote a proposal, the other two questioned it, and they converged on a draft. B and C objected with 5 blocking issues, all fixed in v2, and both signed off. v3 adds the user's later decisions (hosting on AWS, a target of 20 concurrent users) and one race fix both reviewers found. History is in §11.

**Status:** not started. Run the phase 0 gate first (§6).

## 1. Constraints

- **Hosting: AWS.** One always-on container with 1 vCPU and 2 GB (`docs/cloud.md`). `AGENTS.md` still says Railway, which is stale.
- **Load target: 20 concurrent users.** That's 20 people chatting, and any of them may be uploading.
- **Evals must not change.** The public prompt, tools and rankings stay byte-identical, so no paid eval rerun is needed.
- **AGENTS.md rules apply:** small functions, no new dependencies without a written justification, fail fast.

## 2. Decisions

| # | Decision | Choice | Why |
|---|---|---|---|
| D1 | Data model | `source_documents` gets `owner_id uuid NULL` (NULL means public), plus `title`, `status` and `error`. The SEC columns become nullable, enforced by one CHECK. No column is added to chunks. | `_filtered` (`queries.py:47-57`) and `_passages` (`:175-188`) already join `SourceDocument`. The chunk FK already cascades (`document_chunk.py:43`). |
| D2 | Search visibility | `search_filings` searches public documents only (`owner_id IS NULL`), with its schema unchanged. A new tool `search_documents(query)` searches only the user's documents. `prepare` hides it when the user has no ready uploads; pydantic-ai 2.61 omits a tool when `prepare` returns `None`. It shares `deps.searches`, `MAX_SEARCHES` and `MAX_RETRIEVAL_TOKENS` (`agent.py:123-125`). | Evals see today's tools. Uploads can't take `balanced()` slots (`retriever.py:61-84`). Because the counter is shared, a refusal after searching only uploads still passes `evidence_problems` (`validator.py:167-168`). |
| D3 | Chunk reads | `fetch_passages` (`queries.py:191`) and `fetch_neighbors` (`:200`) add `owner_id IS NULL OR owner_id = :viewer`. | `resolve_chunk_id` (`agent.py:198-205`) accepts any full UUID, including one pasted into a question. |
| D4 | Pins | `get_passage` (`projects.py:87-106`, called at `api/projects.py:124`) returns `None` for another user's chunk, so the caller gets the same 422 as for a missing chunk. Label fallbacks: `company` = title, `filing` = "Your upload" (`project_pin.py:37-38`). | Closes the read path and the existence probe. |
| D5 | Owner argument | Retrieval takes `owner_id` or `viewer: UUID \| None = None`, where None means public only, so a forgotten argument fails closed. `retriever.search` passes the owner to `hybrid_ids` **and** to `fetch_passages(viewer=owner_id)` (`retriever.py:105`). `neighbors` passes it to `fetch_neighbors` (`:114`). `answer(..., owner_id)` is keyword-only with no default. `AgentDeps.owner_id` is declared right after `openai`. | A forgotten argument can't leak. The one place it would silently break uploads gets a fast test (§5). |
| D6 | BM25 statistics | `corpus_stats` (`queries.py:106-121`) counts public chunks only. | Uploads can't shift public rankings or leak through IDF. The cache stays valid. |
| D7 | RLS | Drop both `using (true)` read policies (`initial_schema.py:38-41`). RLS stays on with no policy, which denies everything. | Nothing reads these tables as `authenticated`: the frontend has no `supabase.from`, and the backend uses service_role (`supabase.py:7-8`). |
| D8 | Prompt | `instructions.md` is untouched. An `@agent.instructions` function returns `None` when the user has no documents; 2.61 skips empty instructions. When documents exist, it lists up to 20 titles and says the five-company rule (`instructions.md:17`) applies only to filings. The `UNKNOWN_TICKER` reply points to `search_documents` only when documents exist. | The public prompt stays byte-identical. An uploaded TSLA 10-K is reachable. |
| D9 | Extraction | Decided by the phase 0 gate (§6). `pypdf` is the default candidate; Docling is the fallback. | The table-attribution risk is real but unmeasured, and the gate costs nothing to run. |
| D10 | Where ingest runs | **pypdf:** in the API process. `BackgroundTasks` calls `to_thread`, and an `asyncio.Semaphore(UPLOAD_CONCURRENCY)` on `app.state` limits how many run at once. **Docling: a separate worker service.** | **v3 change:** Docling on the one shared vCPU would starve 20 chat streams, so the in-container process pool is dropped. |
| D11 | Original files | Not stored. The tempfile is deleted in `finally`, and the extracted text goes in `markdown` with `\f` page separators. | One-statement delete, no orphaned files, less sensitive data at rest. Revisit if re-ingest or download is ever added. |
| D12 | Formats | PDF only (`%PDF-` magic bytes). | pypdf can't read HTML. Public 10-Ks the corpus doesn't cover belong in the public corpus. |
| D13 | Limits | Per user: 20 MB per file, 10 non-failed documents, **one `processing` upload, enforced by a partial unique index** (§3). Per document: 300 pages and 1,000 chunks, checked before any embedding call. Real 10-Ks are 128-204 chunks. Embedding runs in batches of 50. `token_count = len(text) // 3`, commented as an estimate. | Bounded cost, RAM and queue fairness. **v3:** the index closes the race where two simultaneous uploads both passed a count check. |
| D14 | Upload concurrency | `UPLOAD_CONCURRENCY` is set from the embedding tier (§7). **About 40k TPM:** 1, plus a short sleep between batches so chat queries keep headroom. **Well above 100k TPM:** 2. Not higher on 1 vCPU. | On a low tier, embedding is TPM-bound, so parallel uploads just split the same budget and take chat's headroom. On a high tier, 2 at once halves the wait in the queue. |
| D15 | Stuck rows | At startup the lifespan marks every `processing` row failed, with **no age threshold**. Finalize and the `failed` update are both guarded by `WHERE id=:id AND status='processing'`; finalize rolls back if 0 rows match. Comment: `shortcut: assumes one process; an overlapping deploy fails in-flight uploads; add a claim/lease when scaling out`. | Any `processing` row at startup is orphaned. A 15-minute threshold would leave newer rows stuck forever. |
| D16 | Delete | `delete … where id=:id and owner_id=:me returning id`, with 404 if nothing matched. Chunks cascade. Citation and pin `chunk_id` are set to NULL, and their quote snapshots stay in the owner's threads. | One transactional statement. |
| D17 | Upload transport | A raw request body, `POST /documents?filename=…`, streamed with a byte cap (413) into a `NamedTemporaryFile(delete=False)`. The task receives the file path, never the bytes. | Avoids relying on `python-multipart`, which is only a transitive dependency (`uv.lock:1832`). Queued uploads use no RAM. |
| D18 | Citations | `SourcePassage` gets `title`, its SEC fields become Optional, and a `label` property produces today's string whenever there's a ticker. Used in `recorded()` (`agent.py:95-105`), `validator.py:120` and `messages.py:46`. | Public citation labels stay byte-identical. |

## 3. Schema and migration (one Alembic revision)

```
source_documents:
  add owner_id uuid null references profiles(id) on delete cascade; create index
  add title text null
  add status text not null default 'ready' check (status in ('processing','ready','failed'))
  add error text null
  alter accession_number, ticker, cik, form, fiscal_year, filing_date, source_url drop not null
  alter markdown set default ''
  add check ((owner_id is null and accession_number is not null and ticker is not null
              and cik is not null and form is not null and fiscal_year is not null
              and filing_date is not null and source_url is not null)
          or (owner_id is not null and title is not null))
  create unique index one_processing_upload_per_user
    on source_documents (owner_id) where status = 'processing'
drop policy "signed-in users read filings" on source_documents
drop policy "signed-in users read chunks"  on document_chunks
```

No backfill is needed. The CHECK and the index go in the model's `__table_args__`. Downgrade: delete owned rows, restore NOT NULL, and recreate the policies.

**Before you run this migration:** count how many chunk rows a second user's JWT can read through PostgREST. That number is resume bullet 2, and the migration erases it.

## 4. Request flow

1. **Upload** (`api/documents.py`):
   - Authenticate, then upsert the profile (`chats.py:31`).
   - Return 409 if the user already has 10 non-failed documents.
   - Stream the body into a tempfile. Return 413 past 20 MB and 415 without `%PDF-`, and delete the file on any rejection.
   - Insert the row with status `processing`. An `IntegrityError` on `one_processing_upload_per_user` returns 409 "Wait for your current upload to finish".
   - Schedule `ingest(doc_id, owner_id, path)` and return 202.
2. **Ingest** (`app/uploads/ingest.py`):
   - `try`: take the semaphore, extract with pypdf in `to_thread`, and fail on more than 300 pages or no text. Chunk, check the 1,000-chunk cap, then `embed_texts` in batches of 50.
   - Commit in one transaction: insert the chunks, then run the guarded `ready` update. If 0 rows match, roll back.
   - `except`: run the guarded `failed` update with a safe message, and log the error.
   - `finally`: delete the tempfile.
3. **List:** `GET /documents` returns the owner's documents. The frontend polls every 3 s while one is processing.
4. **Answer:** `orchestrator.py:92` passes `owner_id=uuid.UUID(thread["user_id"])`, which is already owner-checked at `api/chat.py:26-32`. `answer()` loads the titles of ready documents into `deps.documents`.
   - `search_filings` uses `owner_id=None`.
   - `search_documents` uses `owner_id=me`, which also reaches `fetch_passages(viewer=me)`.
   - `read*` uses `viewer=me`.
5. **Delete:** D16.

## 5. File-by-file changes

**Backend**
- `models/source_document.py` and a new `alembic/versions/<new>.py`: §3.
- `retrieval/queries.py`:
  - `_filtered` (47-57) gets `owner_id`; `semantic_search` (60) and `keyword_search` (160) pass it through.
  - For owner-scoped search, `semantic_search` orders by an expression HNSW can't serve, which forces an exact scan over at most 10k rows. Comment why.
  - `corpus_stats` (106-121) becomes public-only.
  - `_passages` (175), `fetch_passages` (191) and `fetch_neighbors` (200) get `viewer`.
  - `SourcePassage` (24-44) gets Optional SEC fields, `title` and `label`.
- `retrieval/retriever.py`:
  - `hybrid_ids` (35) gets `owner_id`.
  - `search` (87) passes `owner_id` through, and passes `viewer=owner_id` to `fetch_passages` (105).
  - `neighbors` (110) passes `viewer` to `fetch_neighbors` (114).
  - New `embed_texts`, carrying over the checks from `ingest/embed_chunks.py:54-70`. `embed_query` (26-32) calls it.
- `assistant/deps.py`: `owner_id` right after `openai`, and `documents: list[str] = field(default_factory=list)`.
- `assistant/agent.py`:
  - `search_documents` with `prepare`, sharing the search counter and budget (123-125).
  - The `@agent.instructions` function and the `UNKNOWN_TICKER` hint (126-127).
  - `read` (208-216) passes `viewer`; `recorded` (95-105) uses `label`.
  - `answer` (243-253) gets a keyword-only `owner_id`.
- Other backend edits:
  - `chat/orchestrator.py:92`: pass `owner_id`.
  - `chat/progress.py:32-33`: add the "Searching your documents" label.
  - `chat/messages.py:46`: title fallback.
  - `grounding/validator.py:120`: use `p.label`.
  - `database/projects.py:87-106`: D4.
- New files: `api/documents.py` and `uploads/ingest.py`. In `main.py`, the lifespan (17-19) adds the semaphore and the sweep, and the routers (32-33) register the new routes.
- Callers that break once `owner_id` is required:
  - `evals/eval_answers.py:110` and `evals/check_answers.py:91`: pass `owner_id=None`.
  - `tests/assistant/test_agent.py:80`: `answer(None, OPENAI, question, owner_id=None)`.
  - `tests/api/test_chat.py:79,168,195`: `fake_answer` takes `owner_id=None`.
- `database/engine.py:7-8`: resize the pool based on the load test (§7).
- `pyproject.toml`: add `pypdf`, with the AGENTS.md justification in the commit message.

**Frontend**
- `lib/http.ts:23-41`: send a raw Blob body, with a longer timeout for uploads.
- `lib/api.ts`: add three document calls.
- `lib/chat-types.ts:5-11`: make the SEC fields nullable.
- `components/DocumentList.tsx` (new), placed in `Sidebar.tsx` between lines 38 and 51. It handles upload, status polling and delete with `confirm()`.
- `components/chat/AnswerText.tsx:40`: show the title when `fiscal_year` is null.
- `components/chat/SourcePanel.tsx`: for uploads, hide "Filed" (`:58`), show the title instead of FY/form (`:91`), change "In the filing" to "In the document" (`:101`), and hide the SEC.gov link (`:107-113`).

## 6. Phase 0: extraction gate (local, free, about 0.25 d)

Run this before any other work. It decides pypdf or Docling.

- **Inputs:**
  - The issuer's own investor-relations PDF of a corpus 10-K (for example Apple FY2024), not a browser print of the EDGAR HTML. Record the source URL. `gold.jsonl` provides ground truth.
  - One table-heavy non-SEC PDF, such as an earnings deck.
- **Run:**
  - pypdf in `plain` mode, and in `layout` mode if the pinned version has it, with page-packed chunks of about 2,000 characters.
  - Docling with `do_ocr=False`, tables on, and HybridChunker plus MarkdownTables copied from `chunk_markdown.py:95-116`.
  - Use a Linux container like the production image.
- **Sample:** 10 figures from the 10-K and 5 from the deck. At least 6 of the 10 must come from tables with two or more period columns, and at least 3 from tables that continue across a page or chunk break.
- **Scoring (the same for both libraries):** read the chunk text exactly as it will be embedded. A figure is **attributable** only if all three hold:
  - the nearest preceding header row and the figure's row are both in that chunk;
  - the figure's row has as many value cells as the header has periods;
  - the figure's position in its row matches its gold period's position in the header.

  Count rows with mismatched cell counts separately. They indicate merged or split cells, which the grounding check (`validator.py:63-65`) can't see.
- **Measure:** wall time per document, and Docling's peak RSS with `/usr/bin/time -v`.
- **Outcomes:**
  - **pypdf (best mode) scores at least 9/10 and 4/5:** ship pypdf in-process.
  - **pypdf fails and Docling passes:** Docling goes in a separate worker service, which needs the user's sign-off against `architecture.md:52` ("one stateless backend"). About +1.5 d.
  - **Both fail:** stop and report to the user. Neither ships.

## 7. Capacity at 20 concurrent users

| Area | Risk | What to do |
|---|---|---|
| **Chat model TPM** (biggest) | One answer can use up to 150k retrieval tokens (`agent.py:59`), so 20 answers in a minute could need millions of tokens. The client retries 429s up to 8 times (`engine.py:10`), so answers slow down rather than fail. This risk exists today, with or without uploads. | Check the chat model's TPM on platform.openai.com → Settings → Limits. Measure real tokens per answer from eval logs, since 150k is only the cap. |
| **Embedding TPM** | Uploads take about 70-100k tokens per 10-K, which is 2-3 min at 40k TPM. The queue grows when many users upload. | Set `UPLOAD_CONCURRENCY` per D14. |
| **Database pool** | At most 24 connections (`engine.py:7-8`), and one question running 12 parallel searches can use all 24. With 20 users asking at once, requests wait and can time out after 30 s. This risk also exists today. | Load test (below). Raise the pool within the Supabase plan's connection limit. |
| **One container (1 vCPU, 2 GB)** | Chat mostly waits on I/O, so one process handles 20 streams. pypdf causes brief CPU spikes. | Fine for pypdf. Docling goes to a worker service (D10). |
| **Deploys** | AWS rolling deploys overlap the old and new containers, so the new container's sweep fails uploads still running in the old one. | Accepted: the user re-uploads, and about $0.01 of embedding is lost. |

**Load test (phase 2, about 0.5 d):** send 20 questions at the same moment to staging, a few of them with an upload running. Record p50/p95 time to first token, p95 total answer time, and the error rate. Tune the pool, then rerun.

## 8. Test plan

**Fast suite**
- `tests/retrieval/test_queries.py`:
  - By default, `_filtered` produces `owner_id IS NULL` with no `OR`; with a uid it produces `= '<uid>'`.
  - `fetch_*` include the viewer OR clause.
  - `corpus_stats` counts public chunks only.
  - `label` falls back to the title.
- `tests/retrieval/test_retriever.py`: `search(..., owner_id=U)` passes `viewer=U` to `fetch_passages`, and `neighbors(..., viewer=U)` passes it to `fetch_neighbors`.
- `tests/assistant/test_agent.py` (FunctionModel):
  - The tool and the instructions are absent when the user has no documents.
  - `owner_id` reaches the retriever from both `search_documents` and `read`.
  - `search_documents` increments `deps.searches`.
  - The `UNKNOWN_TICKER` hint appears only when documents exist.
  - Grounding passes with `ticker=None`.
- `tests/api/test_chat.py`: `stream_turn` passes `thread["user_id"]` as `owner_id`.
- `tests/api/test_documents.py`:
  - 413 and 415 responses.
  - 409 on the 11th document.
  - **Two concurrent uploads from one user return one 202 and one 409** (the unique index).
  - 404 on another user's document and on a public one.
  - 202 schedules the task.
  - The tempfile is deleted on rejection.
- `tests/uploads/test_ingest.py`:
  - Page packing and the `\f` round-trip.
  - The page and chunk caps fail before any embed call.
  - A finalize that matches 0 rows rolls back, and the `failed` update is guarded.
  - The tempfile is deleted on both success and failure.
- `tests/test_main.py`: the sweep SQL has no age condition.
- `tests/chat/test_progress.py`: the new label.
- `tests/api/test_projects.py`: a pin on another user's chunk gets the same 422 as a missing chunk.

**Integration** (`@pytest.mark.integration`, no OpenAI calls)
- **Setup:** users A and B. A uploads a document with a canary chunk `zxqv-canary-7781` and a fixed embedding.
- **As B, nothing is returned from:**
  - `semantic_search` and `keyword_search`, with `owner_id=B` and with `owner_id=None`;
  - `fetch_passages([A_chunk], viewer=B)` and `neighbors(A_chunk, viewer=B)`;
  - a pin on A's chunk (422);
  - `GET` and `DELETE /documents/{A_id}` (404);
  - a PostgREST select with B's JWT (0 rows).
- **As A:**
  - The canary is found, including through `retriever.search(..., owner_id=A)` with a stubbed embedding.
  - An owner-scoped search on a 60-chunk document returns k rows, and `EXPLAIN` shows no HNSW scan.
- **After A deletes:** the chunks are gone and the citation's `chunk_id` is NULL.
- **Crash safety:** `processing` rows created 5 seconds ago and 1 hour ago both become `failed` after startup, and a late finalize of the 5-second row rolls back with no chunks left behind.

**Evals:** no rerun. **Optional, paid, run by the user:** 5 questions with gold figures on one uploaded 10-K PDF from outside the corpus.

## 9. Open items for the user

1. Approve `pypdf` as a runtime dependency, or Docling plus a worker service if the gate fails.
2. Check two numbers on the OpenAI Limits page: the **chat model TPM**, which decides how 20 users feel, and the **embedding TPM**, which sets `UPLOAD_CONCURRENCY`.
3. Review the gate result if attribution is borderline or both libraries fail.
4. Deleted documents keep their quote snapshots in the user's own answers and pins, with a note in the UI. Agree?
5. Update `AGENTS.md` from Railway to AWS.
6. Decide whether to run the optional paid upload quality check.

**Settled:** hosting is AWS. The target is 20 concurrent users. HTML is deferred. Uploads in flight during a deploy fail and are re-uploaded.

## 10. Phases and effort

| Phase | Piece | Days |
|---|---|---|
| 0 | Extraction gate | 0.25 |
| 1 | Migration and model, including the unique index | 0.5 |
| 1 | Retrieval owner/viewer, public statistics, pins | 0.75 |
| 1 | Agent: tool, `prepare`, instructions, deps, labels, citations | 0.75 |
| 1 | Upload, list and delete API; tempfile spool; ingest; sweep | 1 |
| 1 | Frontend: document list, Blob upload, citation and SourcePanel changes, pin label | 1 |
| 1 | Tests, including fixing broken callers and the integration leak and crash tests | 0.75 |
| 2 | Load test at 20 users, then pool tuning | 0.5 |
| | **Total (pypdf path)** | **5.5** |
| Branch | Docling worker service | +1.5 |
| Optional | Paid upload quality check | 0.25 |

## 11. Resume bullets to measure

Never invent numbers. Log each measured result in `docs/improvements.md`, naming the test or run it came from.

1. **Private per-account uploads with zero cross-tenant leaks.** Metric: 0 leaks across [TO MEASURE: N] read paths, from the integration canary test. Phase 1.
2. **Found and closed an existing hole that let any signed-in user read the whole document store over the REST API.** Metric: [TO MEASURE] rows readable before the migration, 0 after. Take the count **before** migrating. Phase 1.
3. **No change to public answers or eval cost.** Metric: a [TO MEASURE: 0-byte] diff of the rendered prompt and tool JSON with `owner_id=None`, before and after (baselines: 56/56 dev, 91% held-out). Phase 1.
4. **Chose the PDF extractor with a pre-registered table-attribution test.** Metric: attributable figures for pypdf and Docling, [TO MEASURE]/10 and [TO MEASURE]/5, plus cell-count mismatches, wall time and RSS. Phase 0.
5. **Runtime ingest with cost and memory bounded before any embedding spend.** Metric: upload-to-ready p50/p95 [TO MEASURE], embedding tokens and $ per 10-K [TO MEASURE], and over-cap uploads rejected with $0 spend (asserted in tests). Phase 1.
6. **Crash-safe ingest.** Metric: 0 stuck or half-visible documents across [TO MEASURE] crash cases, plus one manual mid-ingest restart on staging. Phase 1.
7. **Handles 20 concurrent users.** Metric: p50/p95 time to first token and error rate at 20 concurrent questions, all [TO MEASURE]. Phase 2.

**Claim only if the branch happens:** Docling in a worker service, upload answer accuracy [TO MEASURE]/5, citation support on uploads against the 67/76 baseline, and an uploaded TSLA filing answered instead of refused.

## 12. How the design got here

- **Phase 1 (proposals):** three designs, estimated at 4 to 6 days. All three found the open RLS policies and the `read_chunk` leak. A put Docling in the API process, B used a Postgres-queue worker with Supabase Storage, and C used pypdf with no Storage.
- **Phase 2 (36 cross-questions):** they converged on two search tools and an untouched `instructions.md`, which keeps evals identical. They found the pins leak, a stuck-row bug (a 15-minute threshold leaves newer rows stuck forever), CUDA torch on Linux, and the embedding quota shared with live chat. A and C swapped positions on extraction.
- **Phase 3 (convergence):** A drafted, and B and C raised 5 blocking issues:
  - queued uploads held in RAM, fixed by the per-user cap and the tempfile spool;
  - a process pool broken for good after one OOM kill, fixed by a fresh pool per job (since dropped in v3);
  - a gate score that would have passed pypdf automatically, which B and C each found and which led to the column-position scoring;
  - the viewer not reaching `fetch_passages`, so upload search would silently return nothing.

  All were fixed in v2, and both reviewers signed off.
- **v3 (after the user's decisions):** hosting is AWS, the target is 20 concurrent users, and the unique index closes the concurrent-upload race (B and C each found it). Docling now goes to a worker service because of the single vCPU. Upload concurrency is set by the embedding tier. The load-test phase is new.
