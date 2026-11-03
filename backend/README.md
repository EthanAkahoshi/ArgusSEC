# Backend

This folder is the **FastAPI** service for Document Copilot. FastAPI is a Python web framework: you write normal Python functions and it turns them into HTTP endpoints the frontend can call. This service will own everything the browser shouldn't do itself: talking to Supabase Postgres, running retrieval over the SEC filings, calling OpenAI, and checking that answers cite real sources. Right now it is a scaffold with one `/health` endpoint; the rest is built step by step from [docs/todos.md](../docs/todos.md).

Coding rules for this folder live in [AGENTS.md](AGENTS.md) (read [../AGENTS.md](../AGENTS.md) first). This README is about how to *run and manage* the app.

All commands below are run from the `backend/` folder unless stated otherwise:

```powershell
cd backend
```

---

## 1. Prerequisites

- **Python 3.12+**
- **uv**: the tool that manages Python, the virtual environment and dependencies for this project. A *virtual environment* (the `.venv/` folder) is a private copy of Python plus this project's packages, so they don't clash with anything else on your machine. You never need to "activate" it: prefixing a command with `uv run` runs it inside `.venv` automatically.

Check uv is installed:

```powershell
uv --version
```

If you get `uv : The term 'uv' is not recognized`, uv is installed but not on your `PATH` (the list of folders Windows searches for programs). Either restart VS Code (so it picks up the new PATH), or fix it for the current terminal:

```powershell
$env:Path = "C:\Users\Akahoshi\.local\bin;$env:Path"
```

```bash
# Git Bash equivalent
export PATH="/c/Users/Akahoshi/.local/bin:$PATH"
```

---

## 2. First-time setup

### Install dependencies

```powershell
uv sync
```

This reads `pyproject.toml` (the list of dependencies) and `uv.lock` (the exact versions that were resolved), creates `.venv/` if needed and installs everything into it. It also installs the `app/` folder as a package, so `from app.config import settings` works from uvicorn, tests, scripts and notebooks. Run it again whenever someone changes `pyproject.toml` or `uv.lock`.

### Create your `.env` file

An **env file** (`backend/.env`) holds settings and secrets as `NAME=value` lines. The app reads it at startup. It is listed in `.gitignore`, so it is never committed.

`backend/.env.example` is the committed template with fake values. **Copy** it (don't rename it), then replace the placeholders with real values:

```powershell
Copy-Item .env.example .env    # PowerShell
# cp .env.example .env         # bash
```

### What each variable is

| Variable | What it is | Where to get it |
| --- | --- | --- |
| `SUPABASE_URL` | Your Supabase project's address | Supabase dashboard → **Project Settings** → **API** → Project URL |
| `SUPABASE_ANON_KEY` | Public key; safe in the browser, limited by row-level security | Same page → `anon` `public` key |
| `SUPABASE_SERVICE_ROLE_KEY` | **Secret** admin key that bypasses row-level security | Same page → `service_role` `secret` key |
| `DATABASE_URL` | Postgres connection string used by Alembic and direct DB access | Dashboard → **Project Settings** → **Database** → Connection string (the **direct** one) |
| `OPENAI_API_KEY` | **Secret** key for OpenAI (LLM + embeddings) | platform.openai.com → API keys. Set a spend limit too. |
| `ALLOWED_ORIGINS` | Comma-separated list of frontend URLs allowed to call this API from a browser (see CORS below) | `http://localhost:5173` for local Vite dev; add the Railway frontend URL in production |
| `OPENAI_EMBEDDING_MODEL` | Optional. Embedding model name. Default `text-embedding-3-small` | — |
| `OPENAI_EMBEDDING_DIMENSIONS` | Optional. Embedding vector size. Default `1536` | — |

Step-by-step Supabase account setup: [docs/guides/supabase-setup.md](../docs/guides/supabase-setup.md).

> **Never commit or share secrets.** The `service_role` key, the OpenAI key and the database password give full access. Keep them only in `backend/.env` (locally) and Railway's backend env vars (production). They must **never** go in git, in the frontend, or in any `VITE_*` variable. The frontend only ever gets the URL and the `anon` key.

### `DATABASE_URL` gotchas

- Use the **direct connection** (host `db.<project-ref>.supabase.co`, **port 5432**), not the "transaction pooler" string (port 6543). Alembic migrations need a real session, which the transaction pooler doesn't provide.
- The password must be **URL-encoded**: special characters in it would otherwise break the URL. For example `@` → `%40`, `:` → `%3A`, `/` → `%2F`, `#` → `%23`, `?` → `%3F`, `%` → `%25`. Letters and digits stay as they are.

---

## 3. Running the server

**uvicorn** is the web server that actually runs the FastAPI app. The preferred command:

```powershell
uv run uvicorn app.main:app --reload
```

- `app.main:app` means "in the file `app/main.py`, use the variable called `app`".
- `--reload` restarts the server automatically whenever you save a `.py` file. Use it for local development only.

You can also run the file directly (no auto-reload):

```powershell
uv run python app/main.py
```

Either way the server listens on **http://localhost:8000**. Check it:

- http://localhost:8000/health should return `{"status":"ok"}`
- http://localhost:8000/docs is **Swagger UI**: an interactive page FastAPI generates automatically, listing every endpoint. You can try requests from there with "Try it out".

**To stop the server:** click the terminal it is running in and press `Ctrl+C`.

### "Field required" on startup

The app **fails fast**: if a required setting is missing it refuses to start rather than running half-configured. You'll see something like:

```text
pydantic_core._pydantic_core.ValidationError: 1 validation error for Settings
DATABASE_URL
  Field required [type=missing, ...]
```

The line above `Field required` names the missing variable. Add it to `backend/.env` (check the spelling and that the file is in `backend/`, not the repo root) and start again.

---

## 4. How the app is organized

What exists today:

```text
backend/
├── app/
│   ├── config.py      # All settings, loaded from .env (see section 5)
│   └── main.py        # Creates the FastAPI app, CORS, GET /health
├── tests/
│   ├── conftest.py    # Fake env vars so tests never need a real .env
│   ├── test_config.py # Settings parsing + fail-fast check
│   └── test_main.py   # /health returns 200
├── pyproject.toml     # Dependencies and tool config
└── uv.lock            # Exact resolved versions (commit it, don't edit by hand)
```

**Planned (not created yet).** These folders get added as the todos are worked through; see [AGENTS.md](AGENTS.md#layout-to-be-created-during-build) and [docs/architecture.md](../docs/architecture.md#backend-llm-layer):

```text
backend/
├── alembic/            # Database migrations (todos §3)
├── alembic.ini
├── app/
│   ├── api/            # FastAPI routers (chat, ingest, auth)
│   ├── auth/           # Supabase JWT verification, current-user dependency
│   ├── chat/           # One chat turn end-to-end, streaming
│   ├── assistant/      # PydanticAI agent, outputs, instructions
│   ├── retrieval/      # pgvector + full-text queries, RRF fusion
│   ├── grounding/      # Citation validation
│   ├── database/       # SQLAlchemy models, Supabase client, queries
│   └── prompts/        # Prompt templates (if not kept next to assistant/)
└── ingest/             # One-off ingestion scripts (todos §4)
```

---

## 5. Configuration rules

`app/config.py` is the **only** place that reads environment variables. Everywhere else:

```python
from app.config import settings

settings.SUPABASE_URL
settings.OPENAI_API_KEY.get_secret_value()  # secrets are SecretStr, so they don't print in logs
```

- Never call `os.getenv` or `os.environ[...]` in app code.
- Never call `load_dotenv`; pydantic-settings already reads `.env`.
- If a third-party SDK reads env vars on its own (OpenAI does), pass the value from `settings` explicitly instead.

### Adding a new setting

1. Add a typed field to the `Settings` class in `app/config.py`. No default = required (fails fast if missing). Use `SecretStr` for secrets.
   ```python
   MY_NEW_SETTING: str
   ```
2. Add it to `.env.example` (with an empty or example value, never a real secret) so others know it exists.
3. Add the real value to your own `backend/.env` (and to Railway for production).
4. If it's required, add a fake value to `tests/conftest.py` too, or the test suite will fail on import.

---

## 6. Adding an endpoint

Pattern (follow `main.py`'s style):

- Handlers are `async def`.
- Request and response bodies are **Pydantic models**: classes that describe the data shape. FastAPI uses them to validate input (bad input → automatic `422` error) and to document the endpoint in `/docs`.
- Once `app/api/` exists, put related endpoints in a **router** (a group of endpoints) there, then plug it into the app in `main.py`.

```python
# app/api/example.py
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/example")


class EchoRequest(BaseModel):
    text: str


class EchoResponse(BaseModel):
    text: str
    length: int


@router.post("/echo")
async def echo(body: EchoRequest) -> EchoResponse:
    return EchoResponse(text=body.text, length=len(body.text))
```

```python
# app/main.py
from app.api import example

app.include_router(example.router)
```

Then add a test in `tests/` using `TestClient` like `tests/test_main.py`, and check it appears in http://localhost:8000/docs.

---

## 7. Dependencies

```powershell
uv add <package>          # runtime dependency (the app needs it to run)
uv add --dev <package>    # dev-only (tests, lint)
uv remove <package>
```

`uv add` updates `pyproject.toml` and `uv.lock` and installs the package. Commit both files.

Two rules are built into `pyproject.toml` under `[tool.uv]`:

- `exclude-newer = "7 days"`: uv ignores any package version released in the last 7 days. This protects against freshly published malicious or broken releases.
- `add-bounds = "exact"`: `uv add` pins the exact version (e.g. `fastapi==0.162.0`), so upgrades only happen on purpose.

**Dependency policy** (full text in [../AGENTS.md](../AGENTS.md#dependency-policy)): write it yourself unless the alternative is genuinely hard or error-prone. Prefer the standard library. Before adding a runtime dependency, answer in the commit message:

1. What does it do that we can't write in under 30 lines of clear code?
2. How often is it used?
3. What's its maintenance / transitive-dependency footprint?

---

## 8. Tests and lint

**pytest** runs the tests; **ruff** checks (lints) and formats the code.

```powershell
uv run pytest -m "not integration"   # fast suite: no network, no database
uv run pytest                        # everything, including integration tests
uv run ruff check .                  # find problems
uv run ruff check . --fix            # auto-fix the fixable ones
uv run ruff format .                 # reformat code
```

- **Integration tests** are tests that call real OpenAI / Supabase. Mark them with `@pytest.mark.integration`; they're skipped by `-m "not integration"`. The fast suite must always pass and never touch the network or database.
- **Why tests don't need your `.env`:** `app/config.py` builds `settings` the moment it's imported. `tests/conftest.py` (which pytest loads automatically before any test) sets fake values for every required variable first, so tests work on any machine without secrets.

---

## 9. Database migrations (Alembic)

> **Coming in [todos §3](../docs/todos.md#3-database-schema-alembic).** Alembic is installed, but the `alembic/` folder and models don't exist yet, so these commands won't work until that step is done.

**Alembic** manages database schema changes as versioned Python files called *migrations*. The tables are defined as **SQLAlchemy models** (Python classes) in `app/database/models.py`, and Alembic turns changes to them into migration files. Alembic is the source of truth: don't create or edit tables by hand in the Supabase dashboard.

```powershell
uv run alembic init alembic                                      # once, to set up
uv run alembic revision --autogenerate -m "add document tables"  # after changing models
uv run alembic upgrade head                                      # apply all pending migrations
```

**Review every migration before applying it.** Autogenerate produces a *candidate* in `alembic/versions/`; read it and fix it. It can't reliably produce Supabase/Postgres-specific pieces, which you add by hand:

- `create extension if not exists vector`
- `vector(1536)` columns
- generated `tsvector` columns
- HNSW and GIN indexes
- RLS (row-level security) enablement and policies

Commit the model change and the migration file together. Migrations use `DATABASE_URL`, so it must be the direct connection (port 5432). Details: [docs/guides/backend-setup.md](../docs/guides/backend-setup.md#database-migrations).

---

## 10. Troubleshooting

### `uv` is not recognized

See [Prerequisites](#1-prerequisites): restart VS Code, or run the `$env:Path` line in the current terminal.

### `Field required` / `ValidationError` on startup

A required setting is missing from `backend/.env`. See [above](#field-required-on-startup).

### Port 8000 is already in use

You'll see an error like `[WinError 10048] Only one usage of each socket address ... is normally permitted`. Usually it's a server you started earlier in another terminal. Find it there and press `Ctrl+C`, or find and stop it from PowerShell:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object OwningProcess
Stop-Process -Id <OwningProcess number>
```

Or just run on a different port: `uv run uvicorn app.main:app --reload --port 8001`.

### CORS errors in the browser

**CORS** is the browser's rule that a page from one origin (e.g. `http://localhost:5173`) can't call an API on another origin (`http://localhost:8000`) unless the API says that origin is allowed. If the browser console shows "blocked by CORS policy":

- Check `ALLOWED_ORIGINS` in `backend/.env` includes the exact frontend origin: scheme, host and port, no trailing slash (`http://localhost:5173`, not `http://localhost:5173/`).
- Multiple origins are comma-separated: `ALLOWED_ORIGINS=http://localhost:5173,https://your-frontend.up.railway.app`
- Restart the server after editing `.env`. `--reload` only watches `.py` files, not `.env`.
