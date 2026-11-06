# Project status

Last updated 2026-11-04, on branch `retrieval-and-year-labels`. `main` doesn't have this work yet, and the branch isn't pushed.

Task checklists live in [todos.md](todos.md). This file records what changed, what's next, and the decisions behind it.

## Where things stand

| Phase | State |
| ----- | ----- |
| 0–5: setup, schema, ingestion, retrieval | Done |
| 6: agent and grounding | Done. All 12 eval questions answered in one clean run |
| 7: auth and chat API | Done, including live statuses. Follow-up questions are still open |
| 8: frontend | Done: dark UI, citations, docked source panel, error states |
| Projects (added) | Done: private projects with notes, chats and pinned passages. Migration applied |
| 9–10: pilot readiness and deploy | Not started |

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

### UI and live statuses

- Dark theme only, with a steel blue accent and Geist. There's no light toggle yet.
- `[n]` chips open a source panel docked beside the answer. It covers the answer only on narrow windows. There's no phone layout.
- `chat/progress.py` turns agent events into `data-status` rows, saved with the message. Failures arrive as a `data-failure` part.
- Stop cancels the run and saves nothing. Each failure type has its own notice, with Try again where it helps.
- The UI says "N sources", never "Verified": the validator proves a quote exists, not that it supports the claim.

### Projects

- Each project is private to its owner and holds notes, chats and pinned passages.
- Notes and pins are never sent to the model and never cited.
- A pin's quote must appear in the stored chunk. Pins keep a copy of their labels, so they survive a re-ingest.
- There's no delete button yet, though the API supports it. Chats can't be moved between projects.

### Evidence pane

- Following the [layout research](../reports/Claude%20and%20analyst%20UI%20layout.md): the source panel takes all width beyond the 680px answer, chips preview the quote on hover and focus, and Escape closes the panel and returns to the chip.
- See [the pre-cloud checklist](pre-cloud-checklist.md) for what to test before deploying.

## Decisions made

| Decision | Choice |
| -------- | ------ |
| Chat model | `gpt-5.4-mini` |
| Streaming | Validate first, then stream. Statuses fill the wait |
| Stop, disconnect or switching threads mid-run | Cancel the run and save nothing |
| Answer format | Plain paragraphs and `-` bullets, with no Markdown library |
| Follow-up questions | Include them, as the last stage |
| Failed turn | Save nothing, including the question. It stays on screen with Try again |
| Figure coverage checks | Comma-grouped figures must be in a cited passage. Missing markers and calculations are reported, not enforced |
| Source panel | Docked beside the answer, not an overlay |
| Theme | Dark only for now |
| Projects | Private to each analyst, with pinned passages |

## What's needed next

### Follow-ups and docs

- Load the last 3 turns from the database, with `[n]` markers stripped and earlier chunk ids kept.
- Update `docs/architecture.md`: line 243, line 266 and Request Flow steps 9–10 still describe streaming before validation.
- Use `pnpm tsc -b` for type checks, because `pnpm tsc --noEmit` checks nothing here. Update `frontend/AGENTS.md` and `todos.md` to match.

### Before the pilot

- **Citation coverage:** sentences can carry figures with no `[n]` marker and still pass. The eval flagged 15 in the last run, and the UI now marks them with a dotted underline. The model still needs to cite them, because the brief requires every claim to link to its source.
- **Occasional failures:** results vary between runs, and a simple question still failed once. Expect some "couldn't verify" messages until the rate is measured.
- **Hand checks:** questions 3, 4, 6, 7, 9 and 10 haven't been hand-checked.
- **Spend limit:** set an OpenAI spend limit. Eval and testing spend so far is about $3.87, not counting browser testing.
- **Eval rerun:** the 12-question eval hasn't been run since the Tesla instruction change.
- **Later:** save a regression list of the 10 questions with expected sources (§9).

## Running it locally

```bash
# backend/
uv run python -m app.main

# frontend/
pnpm dev
```

Open `http://localhost:5173`, not `127.0.0.1`, which is a different CORS origin. The backend does not auto-reload, so restart it after changing backend code. `uvicorn --reload` hung twice here and kept serving old code; if a route returns 404 unexpectedly, check `/openapi.json`.

Checks and evals, from `backend/`:

```bash
uv run pytest -m "not integration"
uv run ruff check .
uv run python -m evals.check_retrieval             # small embedding cost
uv run python -m evals.check_answers --question 10  # one question, about $0.05
uv run python -m evals.check_answers --all --yes    # all 12, about $0.60
```
