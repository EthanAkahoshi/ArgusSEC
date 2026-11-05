# Project status

Last updated 2026-11-04, on branch `retrieval-and-year-labels`. `main` doesn't have this work yet, and the branch isn't pushed.

Task checklists live in [todos.md](todos.md). This file records what changed, what's next, and the decisions behind it.

## Where things stand

| Phase | State |
| ----- | ----- |
| 0–5: setup, schema, ingestion, retrieval | Done |
| 6: agent and grounding | Done. All 12 eval questions answered in one clean run |
| 7: auth and chat API | Stage 1 works. Live statuses and follow-up questions are still open |
| 8: frontend | Next, after the phase 7 work below |
| 9–10: deploy and pilot | Not started |

## What was updated

### Retrieval

- Hybrid search: pgvector plus Postgres full-text search, merged in Python with Reciprocal Rank Fusion. See [the retrieval README](../backend/app/retrieval/README.md).
- `evals.check_retrieval` compares semantic, keyword and hybrid results.

### Corpus

The corpus is 25 filings and 4,365 chunks, all re-embedded.

- **Year labels:** tables are now Markdown rows with a repeated header, not `row, column = value` triplets. Split headers such as `Year Ended December 31,` above a row of years fold into one row, so a chunk that starts mid-table still shows its years.
- **Page furniture:** page numbers and running headers are stripped from chunks. They sat inside 37% of chunks and split sentences, which made exact quoting impossible.
- **Known gap:** 11 hedging tables with three-row headers (10 GOOGL, 1 NVDA) still have years in a data row.

### Agent and grounding

- A PydanticAI agent with `search_filings`, `read_chunk` and `read_surrounding_chunks`, using `gpt-5.4-mini`.
- `grounding/validator.py` checks each citation against passages retrieved in that run. It ignores layout (table pipes, bullets, dashes, `$`), but changed words or digits fail.
- Tools show 8-character chunk ids, because the model mistyped full UUIDs.
- `answer()` returns a verified answer or raises `AnswerFailed` (`grounding`, `limit` or `upstream`).
- `evals.check_answers` runs the paid eval and prints validator rejections.

### Chat API (stage 1)

- `POST /chat/stream` runs the real agent. It validates and saves first, then sends citations and replays the text.
- Messages and citations save in one transaction, and a failed turn saves nothing.
- The database engine and OpenAI client are created at startup.
- Windows: `python -m app.main` uses `SelectorEventLoop`, which psycopg's async mode needs.
- A real question was run through the orchestrator and database, and the OpenAI streaming path was confirmed to work.

## Decisions made

| Decision | Choice |
| -------- | ------ |
| Chat model | `gpt-5.4-mini` |
| Streaming | Validate first, then stream. Statuses fill the wait |
| Stop, disconnect or switching threads mid-run | Cancel the run and save nothing |
| Answer format | Plain paragraphs and `-` bullets, with no Markdown library |
| Follow-up questions | Include them, as the last stage |
| Failed turn | Save nothing, including the question. It stays on screen with Try again |
| Figure coverage checks | Report in the eval only, not enforced |

## What's needed next

Each stage ends with something you can run.

### Stage 2: live status updates (phase 7)

- New `backend/app/chat/progress.py` turns agent events into `data-status` parts. Each row has its own id, because parallel searches finish out of order.
- Rows: `Searching Amazon filings, FY2023–FY2024`, `Reading surrounding passages`, `Writing the answer`, `Checking citations`, `Fixing a citation`.
- Run the agent in a task, send a keepalive ping after 15s of silence, and cancel the run on disconnect.
- Save statuses with the message, so reloaded threads show them.
- New `StatusTimeline.tsx`: open during the run, collapsed once text arrives.
- Stream order: `start`, `data-status`, `data-citations`, text, `finish`, `[DONE]`.

### Stage 3: citations (phase 8)

- Add the shadcn `sheet` and `collapsible` components.
- Render `[n]` as clickable chips, opening a source panel with company, filing, date, page or section, quote, excerpt and SEC link.

### Stage 4: errors and states (phase 8)

- Show separate messages for each `AnswerFailed` reason, network or CORS failures, lost connections and HTTP errors.
- Add Stop and Try again buttons, and a notice for `insufficient_evidence` answers.

### Stage 5: follow-ups and docs (phases 7–8)

- Load the last 3 turns from the database, with `[n]` markers stripped and earlier chunk ids kept.
- Update `docs/architecture.md`: line 243, line 266 and Request Flow steps 9–10 still describe streaming before validation.
- Use `pnpm tsc -b` for type checks, because `pnpm tsc --noEmit` checks nothing here. Update `frontend/AGENTS.md` and `todos.md` to match.

### Before the pilot

- **Citation coverage:** sentences can carry figures with no `[n]` marker and still pass. The eval flagged 15 in the last run. The brief requires every claim to link to its source.
- **Occasional failures:** results vary between runs, and a simple question still failed once. Expect some "couldn't verify" messages until the rate is measured.
- **Hand checks:** questions 3, 4, 6, 7, 9 and 10 haven't been hand-checked.
- **Spend limit:** set an OpenAI spend limit. Eval and testing spend so far is about $3.05.
- **Later:** save a regression list of the 10 questions with expected sources (§10).

## Running it locally

```bash
# backend/
uv run uvicorn app.main:app --reload --reload-dir app

# frontend/
pnpm dev
```

Open `http://localhost:5173`, not `127.0.0.1`, which is a different CORS origin. Saving a file under `backend/app` restarts the server and kills a running answer.

Checks and evals, from `backend/`:

```bash
uv run pytest -m "not integration"
uv run ruff check .
uv run python -m evals.check_retrieval             # small embedding cost
uv run python -m evals.check_answers --question 10  # one question, about $0.05
uv run python -m evals.check_answers --all --yes    # all 12, about $0.60
```
