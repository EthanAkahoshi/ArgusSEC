# PDF documents and private uploads: plan (v5)

Two stages:

1. **Stage 1, FinanceBench (local, no cloud work).** Ingest PDFs with Docling as a test user's private documents, search them with a new tool, and run the FinanceBench open-source sample as an accuracy metric.
2. **Stage 2, private uploads for real users.** The upload API, Supabase Storage, one Fargate task per upload, usage caps, worker lockdown and the UI.

Stage 1 builds the parts both stages need (schema, owner-scoped search, the agent tool, Docling ingest), so stage 2 adds only the delivery around them. The public SEC corpus (AAPL, AMZN, GOOGL, MSFT, NVDA 10-Ks) stays shared and unchanged throughout.

This plan came out of a three-architect design review on 2026-11-08, then four rounds of user decisions. History is in §14.

**Status:** phase 0 passed on 2026-11-08 (§8.1, `docs/improvements.md` entry 15). Stage 1 is next.

## 1. Constraints

- **Hosting: AWS.** The API is one always-on ECS Express Mode service on Fargate, with 1 vCPU and 2 GB (`docs/cloud.md`). `AGENTS.md` still says Railway, which is stale.
- **Load target (stage 2): 20 concurrent users.**
- **Extraction: Docling** (user decision). The corpus pipeline only runs Docling on Markdown (`data/chunk_markdown.py:116`). The PDF pipeline, with its layout and table models, is new to this project.
- **FinanceBench is a metric, not a product feature.** It measures how accurate the system is on PDFs. It runs locally and never goes through the API, so usage caps don't apply to it.
- **Public evals must not change.** The public prompt, tools and rankings stay byte-identical, so no paid rerun of `gold.jsonl` is needed.
- **AGENTS.md rules apply:** small functions, no new dependencies without a written justification, fail fast.

## 2. Stages at a glance

| | Stage 1: FinanceBench | Stage 2: users and cloud |
|---|---|---|
| Goal | An accuracy number for PDFs | Real users upload private PDFs |
| Runs where | Your PC, against the Supabase database | AWS (API + Fargate tasks) |
| Builds | Migration 1, owner-scoped retrieval, `search_documents`, Docling ingest function, FinanceBench harness | Migration 2, upload API, Storage, Fargate runner, caps, worker lockdown, UI, deploy |
| Who owns the documents | One FinanceBench test user | Each signed-in user |
| Cost | Embedding (cents) plus answering and judging 150 questions (measure on a pilot) | AWS about a cent per upload, plus OpenAI |
| Effort | About 4.75 days, plus overnight Docling conversion | About 4.5 days |

## 3. Decisions

| # | Stage | Decision | Choice | Why |
|---|---|---|---|---|
| D1 | 1 | Data model | `source_documents` gets `owner_id uuid NULL` (NULL means public), plus `title`, `status` and `error`. The SEC columns become nullable, enforced by one CHECK. No column is added to chunks. | `_filtered` (`queries.py:47-57`) and `_passages` (`:175-188`) already join `SourceDocument`. The chunk FK already cascades (`document_chunk.py:43`). |
| D2 | 1 | Search visibility | `search_filings` searches public documents only (`owner_id IS NULL`), with its schema unchanged. A new tool `search_documents(query, document=None)` searches only the user's documents. `prepare` hides it when the user has no ready documents; pydantic-ai 2.61 omits a tool when `prepare` returns `None`. It shares `deps.searches`, `MAX_SEARCHES` and `MAX_RETRIEVAL_TOKENS` (`agent.py:123-125`). | Public evals see today's tools. Uploads can't take `balanced()` slots (`retriever.py:61-84`). Because the counter is shared, a refusal after searching only uploads still passes `evidence_problems` (`validator.py:167-168`). |
| D3 | 1 | Document filter | `document` is an optional title, which must be one of the user's ready document titles; an unknown title returns a tool error listing the valid ones. It narrows the search to that document. | FinanceBench puts dozens of documents from many companies in one store, and query-only search would mix them. Real users with 10 documents want the same. |
| D4 | 1 | Chunk reads | `fetch_passages` (`queries.py:191`) and `fetch_neighbors` (`:200`) add `owner_id IS NULL OR owner_id = :viewer`. | `resolve_chunk_id` (`agent.py:198-205`) accepts any full UUID, including one pasted into a question. |
| D5 | 1 | Pins | `get_passage` (`projects.py:87-106`, called at `api/projects.py:124`) returns `None` for another user's chunk, so the caller gets the same 422 as for a missing chunk. Label fallbacks: `company` = title, `filing` = "Your upload" (`project_pin.py:37-38`). | Closes the read path and the existence probe. |
| D6 | 1 | Owner argument | Retrieval takes `owner_id` or `viewer: UUID \| None = None`, where None means public only, so a forgotten argument fails closed. `retriever.search` passes the owner to `hybrid_ids` **and** to `fetch_passages(viewer=owner_id)` (`retriever.py:105`). `neighbors` passes it to `fetch_neighbors` (`:114`). `answer(..., owner_id)` is keyword-only with no default. `AgentDeps.owner_id` is declared right after `openai`. | A forgotten argument can't leak. The one place it would silently break uploads gets a fast test (§10). |
| D7 | 1 | BM25 statistics | `corpus_stats` (`queries.py:106-121`) counts public chunks only. | Uploads can't shift public rankings or leak through IDF. The cache stays valid. |
| D8 | 1 | RLS | Drop both `using (true)` read policies (`initial_schema.py:38-41`). RLS stays on with no policy for `authenticated`, which denies everything. | Nothing reads these tables as `authenticated`: the frontend has no `supabase.from`, and the backend uses service_role (`supabase.py:7-8`). Stage 1 puts private FinanceBench documents in the database, so this can't wait for stage 2. |
| D9 | 1 | Prompt | `instructions.md` is untouched. An `@agent.instructions` function returns `None` when the user has no documents; 2.61 skips empty instructions. When documents exist, it lists their titles, says to pass one as `document` when the question is about a specific document, and says the five-company rule (`instructions.md:17`) applies only to filings. The `UNKNOWN_TICKER` reply points to `search_documents` only when documents exist. Titles are cut to 200 characters with newlines removed. | The public prompt stays byte-identical. A user-supplied filename can't add lines to the instructions. |
| D10 | 1 | Extraction | Docling PDF pipeline with `do_ocr=False` and tables on, then HybridChunker with the settings copied from `chunk_markdown.py:95-116`. Each chunk's `page` is its first page, converted to 1-based, and `meta.pages` holds every page it spans, from Docling's provenance. | Same chunker as the corpus, so uploaded chunks look like public ones. Page spans let FinanceBench score retrieval for free. |
| D11 | 1 | Page cap first | Before Docling runs, `len(pypdfium2.PdfDocument(path))` counts pages, and anything over the cap fails with "PDF has N pages; the limit is M". The page cap, the chunk cap and the timeout are set from the largest FinanceBench document, measured in phase 0. | Docling would otherwise convert a 5,000-page PDF in full before the check. `pypdfium2` is already installed with Docling. |
| D12 | 1 | Ingest function | `ingest_pdf(path, doc_id)` in `app/uploads/ingest.py` does the page check, Docling, chunking, the chunk cap, `embed_texts` in batches of 50, and one transaction that inserts chunks and runs the guarded `ready` update (`WHERE id=:id AND status='processing'`, rolled back if 0 rows match). The FinanceBench harness calls it directly; in stage 2 the worker calls it. | One ingest path, tested once, used by both stages. |
| D13 | 1 | Citations | `SourcePassage` gets `title`, its SEC fields become Optional, and a `label` property produces today's string whenever there's a ticker. Used in `recorded()` (`agent.py:95-105`), `validator.py:120` and `messages.py:46`. | Public citation labels stay byte-identical. |
| D14 | 2 | Where ingest runs | **One ECS Fargate task per upload**, in the API's cluster, from a separate `document-copilot-worker` image. The task runs `python -m app.uploads.worker <doc_id> <signed_url>`, which calls `ingest_pdf` and exits. There is no always-on worker. | Docling would starve 20 chat streams on the API's 1 vCPU. An always-on worker would sit idle almost all the time, for about $40-85 a month (list prices, unverified). A task costs $0 when nobody uploads and about a cent per upload. |
| D15 | 2 | Original files | Held in a private Supabase Storage bucket `uploads` at `{owner_id}/{doc_id}.pdf` only until ingest ends. The API's sweep (D20) deletes the object once the row is no longer `processing`. The extracted text stays in `markdown`. | The worker can't see the API's disk. Storage comes with the `supabase` client the backend already depends on (`pyproject.toml:17`). |
| D16 | 2 | Worker lockdown | The worker holds no Supabase `service_role` key (details in §4.2): **(a)** it connects to Postgres as `upload_worker`, a role that can only read and finish rows that are `processing` and insert chunks into them; **(b)** it downloads the PDF from a signed Storage link that expires in 10 minutes, passed in by the API; **(c)** its own secret holds only that database login and an OpenAI key from a separate project, limited to embeddings, with its own budget; **(d)** it runs as `nobody`, with a read-only root filesystem plus one temp volume and no inbound network. The worker reads a small `WorkerSettings` class in `config.py`. | The worker parses untrusted files. If a malicious PDF exploits Docling, the attacker can reach only the 1-2 uploads being processed at that moment and that key's embedding budget. Chats, accounts and other documents stay out of reach. |
| D17 | 2 | Formats and per-user limits | PDF only (`%PDF-` magic bytes). Per user: 20 MB per file, 10 non-failed documents, and **one `processing` upload, enforced by a partial unique index**. Per document: the D11 caps. `token_count = len(text) // 3`, commented as an estimate. | Bounded cost, RAM and queue fairness. The index closes the race where two simultaneous uploads both passed a count check. |
| D18 | 2 | Usage caps | Per user, over a rolling 24 hours: **50 questions**, counted from the user's own messages in `chat_messages` (no delete-thread endpoint exists, so the count can't be dodged), and **20 uploads**, counted from a new `upload_log` table that keeps a row even when the document is deleted. Checked at the start of `POST /chat/stream` (`api/chat.py:41`) and `POST /documents`; over the cap returns 429 "Daily limit reached, try again later". Each answer's token usage is logged. Backstop: a monthly budget on the OpenAI project. | Without it, one user can ask or re-upload all day. Counting questions is simple and easy to explain; logging tokens makes a later switch to a token budget possible. FinanceBench and the other evals call `answer()` directly (`eval_answers.py:110`), so they're exempt with no extra code. |
| D19 | 2 | Global upload cap | `MAX_ACTIVE_UPLOADS` is set from the embedding tier (§9): **about 40k TPM:** 1, plus a short sleep between embedding batches so chat queries keep headroom; **well above 100k TPM:** 2. At the cap, upload returns 429 "Uploads are busy, try again in a minute". The count and the insert run in one transaction under `pg_advisory_xact_lock`. Comment: `shortcut: rejects instead of queueing; add a queued status if 429s show up in logs`. | Embedding shares a TPM budget with live chat queries. It also caps worst-case Fargate spend at 1-2 tasks running around the clock. |
| D20 | 2 | Stuck rows and cleanup | The worker enforces its own deadline, `UPLOAD_TIMEOUT_SECONDS` (from D11), with `signal.alarm`, then runs the guarded `failed` update and exits. As a backstop, the API's sweep marks `processing` rows older than the timeout plus 5 minutes as `failed`, and deletes Storage objects whose rows aren't `processing`. The sweep runs at the start of `GET /documents` and `POST /documents`. | ECS has no task timeout of its own. Ingest doesn't live in the API process, so an API restart must not touch uploads. The frontend polls `GET /documents` every 3 s during an upload, so files are deleted seconds after ingest ends. |
| D21 | 2 | Delete | `delete … where id=:id and owner_id=:me returning id`, with 404 if nothing matched. Chunks cascade. Citation and pin `chunk_id` are set to NULL, and their quote snapshots stay in the owner's threads. Deleting a `processing` row returns 409. Account deletion already cascades from `auth.users` to `profiles` (`initial_schema.py:68`) and then through `owner_id`. | One transactional statement. Blocking delete during ingest avoids racing the worker's finalize. |
| D22 | 2 | Upload transport | A raw request body, `POST /documents?filename=…`, streamed with a byte cap (413) into a `NamedTemporaryFile` on the API, checked for `%PDF-` (415), then uploaded to Storage. The tempfile is deleted in `finally`. | Avoids relying on `python-multipart`, which is only a transitive dependency (`uv.lock:1832`). The size and type checks run before anything leaves the API. |
| D23 | 2 | Starting the task | Setting `UPLOAD_RUNNER: Literal["ecs", "local"]`, required with no default. **ecs:** the API calls `RunTask` through `boto3` (`to_thread`), with `launchType=FARGATE`, the worker task definition, the API's subnets, `assignPublicIp=ENABLED`, and the doc id and signed link as the command. If `RunTask` returns failures, the row is marked `failed` and the API returns 503. **local:** `asyncio.create_subprocess_exec` runs the same worker command in the dev venv. The `ECS_*` settings (`ECS_CLUSTER`, `ECS_WORKER_TASK_DEFINITION`, `ECS_SUBNETS`, `ECS_SECURITY_GROUP`) are required when the runner is `ecs`. | `RunTask` needs SigV4 signing and the ECS task-role credential refresh, both of which `boto3` handles and neither of which belongs in 30 hand-written lines. A public IP for the task's few minutes avoids a NAT gateway (about $32 a month). |
| D24 | 1-2 | Dependencies and image | Docling moves from the `dev` group to a new `worker` group, and `dev` includes `worker`. `torch` is pinned to the PyTorch CPU index. Stage 2's worker image (`backend/Dockerfile.worker`) runs `uv sync --frozen --no-dev --group worker` and downloads Docling's models at build time. The API image is unchanged except for `boto3`. | Default Linux torch wheels pull CUDA, which is gigabytes the task would pull on every start. Baked-in models mean no download at run time. |
| D25 | 2 | Observability | The worker logs one structured line per upload: doc id, outcome, pages, chunks, embedding tokens, and seconds per step. A CloudWatch alarm fires on worker tasks that exit non-zero. | You'd otherwise have no way to see failures, and the same line supplies resume bullets 5 and 6. |
| D26 | 2 | Privacy notice | The upload screen says documents are sent to OpenAI for processing and that OpenAI doesn't train on API data by default. The docs state how long Supabase backups keep deleted documents. | Users are handing over private files. |

## 4. Schema and migrations

### 4.1 Migration 1 (stage 1)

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
  create unique index one_title_per_owner on source_documents (owner_id, title) where owner_id is not null
drop policy "signed-in users read filings" on source_documents
drop policy "signed-in users read chunks"  on document_chunks
```

No backfill is needed. The CHECK and the indexes go in the model's `__table_args__`. Downgrade: delete owned rows, restore NOT NULL, and recreate the policies. Unique titles per owner make the D3 filter unambiguous; stage 2 appends " (2)" on a clash.

**Before you run this migration:** count how many chunk rows a second user's JWT can read through PostgREST. That number is resume bullet 2, and the migration erases it.

### 4.2 Migration 2 (stage 2)

```
create unique index one_processing_upload_per_user
  on source_documents (owner_id) where status = 'processing'
create index processing_uploads on source_documents (created_at) where status = 'processing'
create table upload_log (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete cascade,
  created_at timestamptz not null default now()
)
create index on upload_log (user_id, created_at)
```

The worker's restricted role. The password comes from the worker's secret, so this part runs once by hand in the Supabase SQL editor rather than in the migration:

```sql
create role upload_worker login password '…';
grant usage on schema public to upload_worker;
grant select, update (status, error, markdown) on source_documents to upload_worker;
grant insert on document_chunks to upload_worker;
-- RLS is on, so the role sees only uploads that are mid-processing.
create policy worker_reads on source_documents for select to upload_worker
  using (status = 'processing');
-- Without WITH CHECK, Postgres reuses USING for the new row and 'ready' would be refused.
create policy worker_finishes on source_documents for update to upload_worker
  using (status = 'processing') with check (status in ('ready', 'failed'));
create policy worker_adds_chunks on document_chunks for insert to upload_worker
  with check (exists (select 1 from source_documents d
                      where d.id = document_id and d.status = 'processing'));
```

`ingest_pdf` inserts the chunks before the `ready` update in the same transaction, so the chunk policy sees the row as `processing`. The policies go in the migration; only the role and its password are created by hand.

## 5. FinanceBench harness (stage 1)

FinanceBench's open-source sample is 150 annotated questions over public company PDFs (10-K, 10-Q, 8-K and earnings releases), from `github.com/patronus-ai/financebench`. Each question gives the source `doc_name`, a gold `answer`, and evidence with `evidence_page_num` (zero-based). The repo names no license, so keep the PDFs out of git and check terms before publishing the dataset itself.

- **`data/financebench/download.py`:** fetch `financebench_open_source.jsonl`, `financebench_document_information.jsonl`, and only the PDFs the 150 questions reference, into `data/financebench/` (gitignored, like the corpus payloads).
- **`backend/evals/financebench.py`:**
  1. **Setup:** get or create the test user `financebench@<your domain>` with the Supabase admin client, and upsert its profile.
  2. **Ingest:** for each referenced PDF, skip it if a `ready` row with that title already exists for the test user. Otherwise insert a `processing` row with `title = doc_name` and call `ingest_pdf`. Cache each Docling conversion as JSON under `data/financebench/converted/`, so reruns and chunker changes don't reconvert. Expect many hours on CPU the first time; run it overnight.
  3. **Answer:** for each question, `answer(engine, openai, question, owner_id=test_user)`, with the same run records as `eval_answers.py` (answer, citations, searches, tokens, latency).
  4. **Score:**
     - **Evidence retrieved / cited (free):** did any retrieved chunk, and separately any cited chunk, come from the evidence document with the evidence page (plus 1) inside its `meta.pages`?
     - **Answer correct (paid):** a judge model grades each answer against the gold answer and justification as `correct`, `incorrect` or `refused`. Validate the judge on 20 answers graded by hand with the existing grading-sheet format (`write_grading_sheet`, `eval_answers.py:171`) before trusting it.
  5. **Report:** accuracy, refusal rate, and the two evidence rates, overall and by `question_type` and `doc_type`, plus tokens, dollars and p50/p95 latency per answer. Write it to `evals/runs/` like the existing harness.
- **Setting:** all documents in one store, with the document filter available. This corresponds to FinanceBench's shared-store setting, the hardest one. Say so whenever the number is quoted.
- **Pilot first:** 10 questions, to measure dollars per answer and judge agreement, then the full 150.
- **Caps don't apply:** the harness never calls the API.

## 6. Request flow (stage 2)

1. **Upload** (`api/documents.py`):
   - Authenticate, then upsert the profile (`chats.py:31`).
   - Run the sweep (D20).
   - Return 429 if the user has 20 `upload_log` rows in the last 24 hours, and 409 if they already have 10 non-failed documents.
   - Stream the body into a tempfile. Return 413 past 20 MB and 415 without `%PDF-`.
   - In one transaction: take the advisory lock, return 429 if `MAX_ACTIVE_UPLOADS` rows are `processing`, insert the row as `processing`, and insert an `upload_log` row. An `IntegrityError` on `one_processing_upload_per_user` returns 409 "Wait for your current upload to finish".
   - Upload the tempfile to Storage, create a 10-minute signed link, and start the task (D23). If any step fails, mark the row `failed`, delete any Storage object, and return 503.
   - Delete the tempfile in `finally`, and return 202.
2. **Ingest** (`app/uploads/worker.py`):
   - Set the deadline alarm. Load the row as `upload_worker` and exit if it isn't `processing`.
   - `try`: download the PDF from the signed link to a tempfile and call `ingest_pdf`.
   - `except` (including the deadline): run the guarded `failed` update with a safe message, and log the error.
   - `finally`: delete the tempfile, write the D25 log line, and exit non-zero on failure.
3. **List:** `GET /documents` runs the sweep, then returns the owner's documents. The frontend polls every 3 s while one is processing. Expect "processing" for 1-2 minutes before work starts, while the task starts.
4. **Answer:** `orchestrator.py:92` checks the D18 question cap, then passes `owner_id=uuid.UUID(thread["user_id"])`, which is already owner-checked at `api/chat.py:26-32`. `answer()` loads the titles of ready documents into `deps.documents`.
5. **Delete:** D21.

## 7. File-by-file changes

### Stage 1

**Backend**
- `models/source_document.py` and a new Alembic revision: §4.1.
- `retrieval/queries.py`:
  - `_filtered` (47-57) gets `owner_id` and an optional `document_id`; `semantic_search` (60) and `keyword_search` (160) pass them through.
  - For owner-scoped search, `semantic_search` orders by an expression HNSW can't serve, which forces an exact scan over the owner's chunks. Comment why.
  - `corpus_stats` (106-121) becomes public-only.
  - `_passages` (175), `fetch_passages` (191) and `fetch_neighbors` (200) get `viewer`.
  - `SourcePassage` (24-44) gets Optional SEC fields, `title` and `label`.
- `retrieval/retriever.py`:
  - `hybrid_ids` (35) gets `owner_id` and `document_id`.
  - `search` (87) passes them through, and passes `viewer=owner_id` to `fetch_passages` (105).
  - `neighbors` (110) passes `viewer` to `fetch_neighbors` (114).
  - New `embed_texts`, carrying over the checks from `ingest/embed_chunks.py:54-70`. `embed_query` (26-32) calls it.
- `assistant/deps.py`: `owner_id` right after `openai`, and `documents: dict[str, UUID] = field(default_factory=dict)` (title to id).
- `assistant/agent.py`:
  - `search_documents(query, document=None)` with `prepare`, sharing the search counter and budget (123-125).
  - The `@agent.instructions` function and the `UNKNOWN_TICKER` hint (126-127).
  - `read` (208-216) passes `viewer`; `recorded` (95-105) uses `label`.
  - `answer` (243-253) gets a keyword-only `owner_id`.
- `chat/orchestrator.py:92`: pass `owner_id`. `chat/progress.py:32-33`: add "Searching your documents". `chat/messages.py:46`: title fallback. `grounding/validator.py:120`: use `p.label`. `database/projects.py:87-106`: D5.
- New `uploads/ingest.py`: `ingest_pdf` (D10-D12).
- `evals/financebench.py` and `data/financebench/download.py`: §5.
- Callers that break once `owner_id` is required:
  - `evals/eval_answers.py:110` and `evals/check_answers.py:91`: pass `owner_id=None`.
  - `tests/assistant/test_agent.py:80`: `answer(None, OPENAI, question, owner_id=None)`.
  - `tests/api/test_chat.py:79,168,195`: `fake_answer` takes `owner_id=None`.
- `pyproject.toml`: the `worker` group and the CPU torch index (D24).

**Frontend** (needed even in stage 1 if you open the test user's chats in the app; otherwise it can wait for stage 2)
- `lib/chat-types.ts:5-11`: make the SEC fields nullable.
- `components/chat/AnswerText.tsx:40`: show the title when `fiscal_year` is null.
- `components/chat/SourcePanel.tsx`: for uploads, hide "Filed" (`:58`), show the title instead of FY/form (`:91`), change "In the filing" to "In the document" (`:101`), and hide the SEC.gov link (`:107-113`).

### Stage 2

**Backend**
- Migration 2: §4.2.
- `config.py`: `UPLOAD_RUNNER`, the four `ECS_*` settings with a validator that requires them for `ecs`, `MAX_ACTIVE_UPLOADS`, `UPLOAD_TIMEOUT_SECONDS`, the D18 caps, and a separate `WorkerSettings` class (`WORKER_DATABASE_URL`, `OPENAI_API_KEY`, the embedding settings).
- New `api/documents.py` (upload, list, delete, sweep), `uploads/runner.py` (`start_worker` for both runners) and `uploads/worker.py` (the entrypoint, §6.2).
- `api/chat.py` or `chat/orchestrator.py`: the question cap and token logging (D18).
- `main.py`: register the documents router (32-33).
- `database/engine.py:7-8`: resize the pool based on the load test (§9).
- `pyproject.toml`: add `boto3` to runtime dependencies, with the AGENTS.md justification in the commit message (D23).

**Deploy** (`backend/deploy/`, and a new section in `docs/cloud.md`)
- `Dockerfile.worker` (D24) and a second ECR repository, `document-copilot-worker`.
- `worker-task.json`: a Fargate task definition sized from phase 0's peak RSS, with `readonlyRootFilesystem`, a temp volume, user `nobody`, the worker's own secret, and its own log group.
- The `upload_worker` role (§4.2), its secret, and a separate OpenAI project with an embeddings-only key and a budget.
- A new API task role, `documentCopilotApiTaskRole`, with `ecs:RunTask` on the worker task definition and `iam:PassRole` on `ecsTaskExecutionRole`. The Express Mode service is updated to use it.
- A security group for the worker with no inbound rules, and a CloudWatch alarm on failed worker tasks (D25).
- **Deploy order:** migration 2, then the worker image and task definition, then the API, then the frontend last, so the upload button never appears before the backend can serve it. To roll back, redeploy the previous frontend.

**Frontend**
- `lib/http.ts:23-41`: send a raw Blob body, with a longer timeout for uploads.
- `lib/api.ts`: add three document calls.
- `components/DocumentList.tsx` (new), placed in `Sidebar.tsx` between lines 38 and 51: upload, status polling, delete with `confirm()`, the 429 messages, and the privacy notice (D26).

## 8. Phase 0: Docling gate (local, free, about 0.5 d)

Run this before any other work. It confirms Docling is good enough on PDFs and sets the caps.

- **Inputs:** after `download.py`, three FinanceBench PDFs (a 10-K, a 10-Q and an earnings release with dense tables), with their evidence pages as ground truth. Also the largest FinanceBench PDF by page count, for timing.
- **Run:** Docling with `do_ocr=False`, tables on, and HybridChunker plus MarkdownTables copied from `chunk_markdown.py:95-116`. Run it in the dev venv first; in stage 2, repeat the memory measurement inside `Dockerfile.worker` (Linux, CPU torch).
- **Sample:** 15 figures from evidence pages. At least 9 must come from tables with two or more period columns, and at least 3 from tables that continue across a page or chunk break.
- **Scoring:** read the chunk text exactly as it will be embedded. A figure is **attributable** only if all three hold:
  - the nearest preceding header row and the figure's row are both in that chunk;
  - the figure's row has as many value cells as the header has periods;
  - the figure's position in its row matches its gold period's position in the header.

  Count rows with mismatched cell counts separately. They indicate merged or split cells, which the grounding check (`validator.py:63-65`) can't see.
- **Measure:**
  - Page counts of every referenced FinanceBench PDF. The page cap is the largest plus 20%, and the chunk cap comes from that document's chunk count the same way.
  - Wall time per page, which sets `UPLOAD_TIMEOUT_SECONDS` (the largest document's time plus 50%) and predicts the overnight conversion.
  - Peak RSS, with `/usr/bin/time -v` on Linux. Stage 2's task gets the smallest Fargate memory size of at least 1.5× peak.
- **Outcomes:**
  - **At least 13/15 attributable:** build stage 1.
  - **Fewer:** stop and report to the user. The FinanceBench number would mostly measure extraction errors.

### 8.1 Result (2026-11-08): passed

Scripts: `data/download_financebench.py` and `data/financebench_gate.py`. Outputs are in `data/financebench/gate/` (gitignored).

| Measure | Result |
|---|---|
| Attributable figures | **16/16** (15 sampled + 1 added for a third split-table case); 3 split-table cases, all with the header repeated in the continuation chunk |
| Rows with a cell count unlike their header | **0 of 4,043**, across the 4 converted documents |
| FinanceBench set | 150 questions, 84 PDFs, 32 companies, 12,013 pages |
| Largest document | PepsiCo FY2021 10-K: 549 pages, 794 chunks, 746 s, peak 6.4 GB |
| Speed | 1.4–7.2 s/page on a 16-core PC (table-dense pages slowest; runs overlapped, so inflated) |
| Peak memory | 1.9–6.4 GB (Windows peak working set) |
| Page offset | Docling page = FinanceBench `evidence_page_num` + 1, confirmed |

**Settings from this result:**
- **Page cap: 660** (549 plus 20%). The old 300 would have rejected 4 FinanceBench documents.
- **Chunk cap: 1,000** (794 is the largest).
- **Overnight conversion:** about 12,000 pages at about 1.5–2 s/page for 10-Ks is roughly 5–7 hours in one process. This PC has 32 GB, so 3 processes in parallel fit even with PepsiCo's 6.4 GB peak.
- **Stage 2 sizing (provisional):** 1.5× the 6.4 GB peak is about 10 GB, so a 2 vCPU / 10-12 GB task. `UPLOAD_TIMEOUT_SECONDS` must be measured on that task size, since this PC is much faster than 2 vCPUs.

## 9. Capacity at 20 concurrent users (stage 2)

| Area | Risk | What to do |
|---|---|---|
| **Chat model TPM** (biggest) | One answer can use up to 150k retrieval tokens (`agent.py:59`), so 20 answers in a minute could need millions of tokens. The client retries 429s up to 8 times (`engine.py:10`), so answers slow down rather than fail. This risk exists today. | Check the chat model's TPM on platform.openai.com → Settings → Limits. FinanceBench's token log gives real tokens per answer. |
| **Embedding TPM** | A 10-K is about 70-100k tokens, which is 2-3 min at 40k TPM. | Set `MAX_ACTIVE_UPLOADS` per D19. |
| **Database pool** | At most 24 connections (`engine.py:7-8`), and one question running 12 parallel searches can use all 24. Requests wait and can time out after 30 s. This risk exists today. Each worker holds one more connection. | Load test (below). Raise the pool within the Supabase plan's connection limit. |
| **API container (1 vCPU, 2 GB)** | Chat mostly waits on I/O. Uploads add only a 20 MB stream and a Storage upload. | Fine. Docling never runs here. |
| **Worker start time** | Fargate pulls the multi-GB worker image on every start, so an upload waits 1-2 minutes before work begins. | Accepted; the UI polls. If it bothers users, enable SOCI lazy loading on the image. |
| **Fargate cost** | Per-second billing, 1-minute minimum. A 2 vCPU / 8 GB task for 5 minutes is about $0.01 (list prices, unverified). D19 caps the worst case at 1-2 tasks around the clock. | Confirm against phase 0's sizing and the AWS pricing page. Covered by the existing $75 budget alert. |

**Load test (about 0.5 d):** send 20 questions at the same moment to staging, a few of them with an upload running. Record p50/p95 time to first token, p95 total answer time, and the error rate. Tune the pool, then rerun.

## 10. Test plan

### Stage 1, fast suite
- `tests/retrieval/test_queries.py`: by default `_filtered` produces `owner_id IS NULL` with no `OR`, and with a uid `= '<uid>'`; the document filter adds `document_id`; `fetch_*` include the viewer OR clause; `corpus_stats` counts public chunks only; `label` falls back to the title.
- `tests/retrieval/test_retriever.py`: `search(..., owner_id=U)` passes `viewer=U` to `fetch_passages`, and `neighbors(..., viewer=U)` passes it to `fetch_neighbors`.
- `tests/assistant/test_agent.py` (FunctionModel):
  - The tool and the instructions are absent when the user has no documents.
  - `owner_id` reaches the retriever from both `search_documents` and `read`.
  - `search_documents` increments `deps.searches`, and an unknown `document` returns the valid titles.
  - The `UNKNOWN_TICKER` hint appears only when documents exist. Titles are cut and stripped of newlines.
  - Grounding passes with `ticker=None`.
  - **The rendered prompt and tool JSON with `owner_id=None` match a saved snapshot of today's** (resume bullet 3).
- `tests/api/test_chat.py`: `stream_turn` passes `thread["user_id"]` as `owner_id`.
- `tests/uploads/test_ingest.py` (Docling and embedding stubbed): the page cap fails before Docling runs, the chunk cap fails before any embed call, a finalize that matches 0 rows rolls back, and page spans land in `meta.pages` as 1-based.
- `tests/evals/test_financebench.py`: the evidence-page match handles the zero-based offset and multi-page chunks.
- `tests/api/test_projects.py`: a pin on another user's chunk gets the same 422 as a missing chunk.

### Stage 1, integration (`@pytest.mark.integration`, no OpenAI calls)
- **Setup:** users A and B. A owns a document with a canary chunk `zxqv-canary-7781` and a fixed embedding.
- **As B, nothing is returned from:** `semantic_search` and `keyword_search` with `owner_id=B` and with `owner_id=None`; `fetch_passages([A_chunk], viewer=B)` and `neighbors(A_chunk, viewer=B)`; a pin on A's chunk (422); a PostgREST select with B's JWT (0 rows).
- **As A:** the canary is found, including through `retriever.search(..., owner_id=A)` with a stubbed embedding, and with `document_id` set.
- **Ingest end to end:** a small real PDF goes to `ready` with Docling running and embedding stubbed.

### Stage 2, fast suite
- `tests/api/test_documents.py` (Storage and the runner stubbed):
  - 413 and 415, with nothing sent to Storage. 409 on the 11th document. **Two concurrent uploads from one user return one 202 and one 409.** 429 at `MAX_ACTIVE_UPLOADS`, and 429 on the 21st upload in 24 hours even after deletes.
  - 404 on another user's document and on a public one; 409 on deleting a processing row.
  - 202 uploads to Storage, creates a signed link, and starts the worker. A Storage or `RunTask` failure marks the row `failed`, removes the object, and returns 503.
  - The tempfile is deleted on success and on every rejection.
  - The sweep fails only rows older than the timeout plus 5 minutes, and deletes objects only for rows that aren't `processing`.
- `tests/api/test_chat.py`: the 51st question in 24 hours returns 429.
- `tests/uploads/test_runner.py`: `ecs` builds the expected `RunTask` arguments (stubbed client) and raises on `failures`; `local` builds the expected command.
- `tests/uploads/test_worker.py`: a row that isn't `processing` exits without work, the deadline marks the row `failed`, and the tempfile is deleted either way.
- `tests/test_config.py`: `UPLOAD_RUNNER=ecs` without the `ECS_*` settings fails at startup.
- `tests/chat/test_progress.py`: the new label.

### Stage 2, integration
- **As B:** `GET` and `DELETE /documents/{A_id}` return 404, and a Storage read of A's object with B's JWT fails.
- **As `upload_worker`:** a `select` on `chat_messages`, `profiles` or a `ready` document returns nothing or is denied; it can finish a `processing` row, and it can't change a `ready` one.
- **After A deletes:** the chunks are gone and the citation's `chunk_id` is NULL.
- **Crash safety:** an old `processing` row becomes `failed` on the next list, a newer one is left alone, and a late finalize of a swept row rolls back with no chunks left behind.

**Staging, once:** one real upload through the `ecs` runner, recording task start time and total time, plus one task stopped by hand mid-ingest to confirm the sweep cleans it up.

**Public evals:** no rerun, guarded by the prompt snapshot test.

## 11. Open items for the user

1. **Stage 1:** pick the judge model for FinanceBench, and confirm you'll run the paid pilot (10 questions) and then the full 150.
2. **Stage 2:** approve `boto3` as a runtime dependency of the API (D23).
3. **Stage 2:** check two numbers on the OpenAI Limits page: the **chat model TPM**, which decides how 20 users feel, and the **embedding TPM**, which sets `MAX_ACTIVE_UPLOADS`.
4. Review the gate result if attribution is borderline or Docling fails.
5. Deleted documents keep their quote snapshots in the user's own answers and pins, with a note in the UI. Agree?
6. Update `AGENTS.md` from Railway to AWS, and `architecture.md:52` from "one stateless backend" to one stateless API service plus on-demand worker tasks.

**Settled:** hosting is AWS. The target is 20 concurrent users. Extraction is Docling, in a one-off Fargate task per upload. FinanceBench runs first, as a metric, exempt from caps. Per-user caps are 50 questions and 20 uploads a day. HTML is deferred.

## 12. Phases and effort

| Stage | Piece | Days |
|---|---|---|
| 0 | Docling gate, FinanceBench download, page counts | 0.5 |
| 1 | Migration 1 and model | 0.5 |
| 1 | Retrieval owner/viewer/document filter, public statistics, pins | 0.75 |
| 1 | Agent: tool, `prepare`, instructions, deps, labels, citations | 0.75 |
| 1 | `ingest_pdf`: page check, Docling, page spans, embedding, finalize | 0.75 |
| 1 | FinanceBench harness: user, ingest with conversion cache, answers, evidence scoring, judge, report | 1 |
| 1 | Tests, including broken callers, the prompt snapshot and the leak tests | 0.5 |
| | **Stage 1 total** (plus overnight conversion and the paid run) | **4.75** |
| 2 | Migration 2, upload API, Storage, caps, global cap, sweep, runner | 1.25 |
| 2 | Worker entrypoint and deadline; deploy: image, ECR, task definition, IAM, worker role and secret, alarm, `cloud.md` | 1 |
| 2 | Frontend: document list, Blob upload, citation and SourcePanel changes, pin label, notices | 1 |
| 2 | Tests | 0.75 |
| 2 | Load test at 20 users, then pool tuning | 0.5 |
| | **Stage 2 total** | **4.5** |

## 13. Resume bullets to measure

Never invent numbers. Log each measured result in `docs/improvements.md`, naming the test or run it came from.

1. **FinanceBench accuracy on PDFs.** Metric: [TO MEASURE]% correct and [TO MEASURE]% refused on the 150-question open-source sample, shared-store setting, with evidence retrieved on [TO MEASURE]% and cited on [TO MEASURE]%, and $[TO MEASURE] per answer. The judge's agreement with hand grades is [TO MEASURE]/20. Stage 1.
2. **Found and closed an existing hole that let any signed-in user read the whole document store over the REST API.** Metric: [TO MEASURE] rows readable before migration 1, 0 after. Take the count **before** migrating. Stage 1.
3. **No change to public answers or eval cost.** Metric: the prompt and tool snapshot test passes with `owner_id=None` (baselines: 56/56 dev, 91% held-out). Stage 1.
4. **Validated Docling on PDFs with a pre-registered table-attribution test.** Metric: 16/16 attributable figures and 0 of 4,043 table rows with mismatched cells; 1.4–7.2 s/page and a 6.4 GB peak on the largest document (§8.1). Phase 0, done.
5. **Private per-account documents with zero cross-tenant leaks.** Metric: 0 leaks across [TO MEASURE: N] read paths, from the integration canary tests. Stages 1-2.
6. **Scale-to-zero document ingest on AWS Fargate, with a least-privilege worker.** Metric: $0 idle cost, $[TO MEASURE] of compute per upload, upload-to-ready p50/p95 [TO MEASURE], and chat time to first token during an upload [TO MEASURE] versus without. Stage 2.
7. **Cost bounded per user and per document.** Metric: embedding tokens and $ per 10-K [TO MEASURE], and over-cap requests rejected with $0 spend (asserted in tests). Stage 2.
8. **Crash-safe ingest.** Metric: 0 stuck or half-visible documents across [TO MEASURE] crash cases, plus one task stopped by hand on staging. Stage 2.
9. **Handles 20 concurrent users.** Metric: p50/p95 time to first token and error rate at 20 concurrent questions, all [TO MEASURE]. Stage 2.

## 14. How the design got here

- **Phase 1 (proposals):** three designs, estimated at 4 to 6 days. All three found the open RLS policies and the `read_chunk` leak. A put Docling in the API process, B used a Postgres-queue worker with Supabase Storage, and C used pypdf with no Storage.
- **Phase 2 (36 cross-questions):** they converged on two search tools and an untouched `instructions.md`, which keeps evals identical. They found the pins leak, a stuck-row bug, CUDA torch on Linux, and the embedding quota shared with live chat.
- **Phase 3 (convergence):** B and C raised 5 blocking issues (queued uploads in RAM, a process pool broken by one OOM kill, a gate score that would have passed pypdf automatically, and the viewer not reaching `fetch_passages`). All were fixed in v2, and both reviewers signed off.
- **v3:** hosting is AWS, the target is 20 concurrent users, and a unique index closes the concurrent-upload race. A load-test phase was added.
- **v4 (user chose Docling):** pypdf was dropped. An always-on worker was rejected for sitting idle at about $40-85 a month; Docling runs in a one-off Fargate task per upload instead, with Supabase Storage for the handoff, a global cap, and a worker deadline plus an age-based sweep.
- **v5 (user review):** FinanceBench became the accuracy metric and moved first, as stage 1 with no cloud work, so the plan split into two stages around a shared `ingest_pdf`. A document filter was added because FinanceBench puts many companies in one store. Added per-user daily caps (with evals exempt by design), a least-privilege worker with no `service_role` key, the page count before Docling, caps sized from FinanceBench's largest document, worker logging and an alarm, a privacy notice, title sanitizing, and a deploy order.