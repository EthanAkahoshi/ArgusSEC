# Todos

Build order follows [architecture.md](architecture.md#implementation-sequence), except that retrieval comes before auth and UI. Retrieval quality is the biggest risk, so prove it from a script first.

## 0. Local setup

- [x] Python 3.12+, Node 20+
- [x] Install `uv` and `pnpm`
- [x] Download the SEC sample: `uv run data/download.py` (25 10-Ks, 2021–2025)
- [x] Put your own contact in `USER_AGENT` in `data/download.py`

## 1. Accounts and keys

- [x] Create a Supabase project ([guide](guides/supabase-setup.md)) and save the DB password
- [x] Collect the project URL, anon key, service_role key and direct DB connection string
- [x] Auth: email provider only; turn off "Confirm email" for local dev
- [ ] Create an OpenAI API key and set a spend limit

## 2. Backend scaffold

- [x] `uv add` the runtime and dev deps listed in [backend-setup.md](guides/backend-setup.md#init-from-empty-backend)
- [x] Add `[build-system]` and hatch wheel config to `pyproject.toml` so `from app...` imports work
- [x] `app/config.py`: pydantic-settings that fails fast on missing env vars
- [x] Create `backend/.env` (gitignored) with `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`, `OPENAI_API_KEY`, `ALLOWED_ORIGINS`
- [x] `app/main.py` with `GET /health` and CORS
- [x] `uv run uvicorn app.main:app --reload` returns 200 on `/health`
- [x] Set up pytest and ruff; `pytest -m "not integration"` passes

## 3. Database schema (Alembic)

- [x] `uv run alembic init alembic`; point `env.py` at the app metadata and `settings.DATABASE_URL` (a port-5432 session connection, not the 6543 transaction pooler)
- [x] SQLAlchemy models: `source_documents`, `document_chunks`, `profiles`, `chat_threads`, `chat_messages`, `message_citations`
- [x] Generate the first migration, then add by hand: `create extension vector`, `vector(1536)`, a generated `tsvector`, HNSW and GIN indexes, RLS and policies
- [x] Review it, then `uv run alembic upgrade head`; check the tables in the Supabase dashboard

## 4. Ingestion (`backend/ingest/`)

- [x] Parse 10-K HTML into Markdown; keep page and section markers for citations
- [x] Chunk with section and page metadata (ticker, year, filing date, accession number, source offsets)
- [x] Embed with OpenAI in batches
- [x] Write documents and chunks to Supabase; make reruns idempotent (key on accession number)
- [x] Unit tests for parsing and chunking
- [x] Run on all 25 filings and sanity-check the chunk counts and a few rows

## 5. Retrieval (`app/retrieval/`)

- [x] pgvector semantic query
- [x] Postgres full-text query (lexemes OR'd, standalone numbers dropped; years go through the filter)
- [x] RRF fusion in Python, with unit tests
- [x] Neighbor-chunk lookup
- [x] CLI check (`uv run python -m evals.check_retrieval`): run the 10 [client brief](client-brief.md#example-analyst-questions) questions and confirm the right passages come back. Single-company questions retrieve the right filings; multi-company ones (6–10) need one filtered search per company, which is the agent's job

## 6. Agent and grounding

- [x] `assistant/outputs.py`: `GroundedAnswer`, `Citation`, `SourcePassage`
- [x] `assistant/instructions.md`: answer only from passages, cite every claim, say so when evidence is missing, no investment advice
- [x] PydanticAI agent with tools: `search_filings`, `read_chunk`, `read_surrounding_chunks`
- [x] `grounding/validator.py`: every citation must map to a retrieved chunk; otherwise return a controlled failure
- [x] Tests for citation extraction and grounding enforcement
- [x] Run the 10 questions end to end; question 10 must refuse to infer beyond the filings

## 7. Auth and chat API

- [x] `auth/dependencies.py`: verify the bearer token against Supabase Auth and provide `get_current_user`
- [x] Thread CRUD endpoints, scoped to the user (403 on other users' threads)
- [x] `POST /chat/stream` streams AI SDK-compatible parts with text deltas and citations
- [x] Persist messages and citations after the run succeeds

## 8. Frontend

- [x] Scaffold per [frontend-setup.md](guides/frontend-setup.md); add `.npmrc` with `minimum-release-age=10080`
- [x] `src/lib/env.ts`, `supabase.ts`, `http.ts`, `api.ts`
- [x] Email sign-in and sign-up pages, plus protected routes
- [x] Thread list and chat page using AI SDK `useChat` pointed at FastAPI
- [x] Citation chips that open the source passage (company, filing, date, page, excerpt)
- [x] Empty, loading and error states (network/CORS errors shown separately from HTTP errors)
- [x] `pnpm tsc --noEmit` and `pnpm lint` pass

## 9. Pilot readiness

Goal: 5 senior analysts can use it for a week and report ≥3 hours saved per analyst per week.

- [ ] README "Running locally" section: copy-paste commands for backend + frontend + env vars
- [ ] Seed or document how to ingest/update the corpus
- [ ] Smoke-test all 10 example questions from the client brief
- [ ] Confirm chat history persists across sessions
- [ ] Confirm ~40-user scale assumptions (no hardcoded single-user shortcuts)
- [ ] Basic structured logging on backend (`structlog`) for debugging failed turns
- [ ] Review latency: streaming starts within a few seconds for typical queries
- [ ] Re-enable "Confirm email"; restrict sign-up to Driftwood emails
- [ ] Keep a regression list of the 10 questions with expected sources
- [ ] Hand off to the 5-analyst pilot

## 10. Deploy (Railway)

- [ ] Backend service: uvicorn start command and env vars
- [ ] Frontend service: static Vite build and `VITE_*` env vars
- [ ] Set `ALLOWED_ORIGINS` to the frontend URL; add the frontend URL to the Supabase Auth redirect list
- [ ] Production smoke test: sign up, ask a question, open a citation
