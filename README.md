# Document Copilot

**An AI research assistant that answers questions about SEC filings, with every figure cited to the exact passage it came from.**

Ask *"How did Microsoft's cloud revenue change from 2022 to 2024?"* and it searches the filings, reads the relevant passages, does the arithmetic, and streams back an answer where each number links to its quoted source. If it can't verify an answer against the filings, it says so instead of guessing.

**Live:** [argus.argussec.org](https://argus.argussec.org). It's invite-only; demo access is available on request.

**Stack:** Python · FastAPI · PydanticAI · React · TypeScript · PostgreSQL (pgvector + full-text search) · Supabase · OpenAI · Docker · AWS EC2

![An answer comparing risk factors across five companies, with numbered citations; the source panel shows the quoted sentence highlighted in Apple's FY2025 10-K](docs/images/answer-with-sources.png)
*Each numbered chip is a citation. Clicking one opens the filing with the quoted text highlighted in context.*

---

## Results

Measured on questions the system was never tuned on, unless a row says otherwise.

| What was measured | Result |
|---|---|
| **Accuracy on FinanceBench**, a public benchmark of financial-filing questions (122 questions, over 10,000 pages of filings) | **85.2%**, against 41.8% for the same model with no retrieval |
| **Citations that fully support their claim** (76 sampled from held-out answers, blind-graded) | **88%**. The grader caught 8 of 8 deliberately planted wrong citations. |
| **Search recall:** the right passage in the top 8 results (849 query–passage pairs) | **99.2%** with hybrid search, against 89.6% for vector search alone |
| **Answers containing a figure with no citation** | **12% → 0%** on dev questions, and 4% on both held-out sets |
| **p95 latency** (dev questions) | **−31%** (10.8s → 7.4s) |

How each number was produced, including its limits, is in [docs/metrics-summary.md](docs/metrics-summary.md). Every figure traces back to a run file in [backend/evals/runs/](backend/evals/runs/).

## What makes it different

Most RAG demos retrieve some text and let the model write freely. This project focuses on two harder problems: **can you trust the answer, and can you prove how good it is?**

**1. Answers are checked before you see them.** A validator ([backend/app/grounding/validator.py](backend/app/grounding/validator.py)) rejects a draft answer if:
- a quote doesn't appear in the passages the agent actually retrieved;
- a figure isn't supported by the passage it cites;
- a calculation, such as growth or a difference, doesn't follow from the figures shown.

The agent gets a specific reason and retries. If it still can't produce a verified answer, the user gets an honest "couldn't verify" instead of a confident guess.

**2. It's an agent, not a fixed pipeline.** It decides what to search for, can read neighbouring passages for context, and resolves companies and fiscal years, including multi-year and cross-company comparisons. Hard limits cap the searches, tokens and time per answer.

**3. Hybrid search built in Postgres.** Vector search (pgvector) and keyword search run in parallel and are merged with reciprocal rank fusion. Keyword results are ranked with **BM25 implemented from scratch**, computed from Postgres's own stored text index, so no extension or schema change was needed ([backend/app/retrieval/](backend/app/retrieval/)).

**4. Evaluation run like an experiment.**
- **Held-out sets:** two, each run once on a version frozen before the run.
- **Noise floor:** measured by running identical code twice, so small differences aren't claimed as gains.
- **Offline replay harness:** re-runs every logged search against a retrieval change with no model calls, so search experiments cost almost nothing.
- **Rejected changes are recorded too.** For example, a retrieval tweak that looked better offline was dropped after a full run showed 3 fewer correct answers and 46% slower p95.

The full log of iterations, including the ones that failed, is in [docs/improvements.md](docs/improvements.md).

## Screenshots

| Start screen | Projects with notes and pinned passages |
|---|---|
| ![Start screen with suggested questions and the covered filings](docs/images/home.png) | ![A project page with notes, its chats, and a pinned passage from Apple's 10-K](docs/images/project.png) |

## How it works

```mermaid
flowchart LR
    U[Analyst in browser] -->|question| FE[React app]
    FE -->|streaming request| API[FastAPI]
    API --> AG[PydanticAI agent]
    AG -->|search / read| R[Hybrid retrieval]
    R --> PG[(Postgres: pgvector + full-text, 25 10-K filings)]
    AG -->|draft answer| V{Citation validator}
    V -->|rejected, with reason| AG
    V -->|verified| API
    API -->|answer + citations| FE
```

Corpus: 25 annual reports (10-Ks) from Apple, Microsoft, NVIDIA, Amazon and Alphabet, fiscal years 2021–2025, split into 4,365 passages.

## Engineering

- **Full stack:** streaming chat API, user accounts (Supabase Auth), private projects with notes and pinned sources, a database schema with migrations (Alembic), and a React UI with a source panel showing each quote in context.
- **Tests:** about 330 pytest tests, plus ruff linting.
- **Deployment:**
  - Docker on AWS EC2 behind Caddy, with automatic HTTPS.
  - Invite-only access through Supabase Auth.
  - Secrets kept off the image and out of git.
- **Security review before launch:**
  - access control on every route;
  - SQL and prompt-injection paths;
  - a Content-Security-Policy;
  - API docs closed;
  - identical responses for missing and forbidden resources.

## Limitations

- **Small evaluation sets:** 54 and 45 held-out questions, so results carry several points of uncertainty.
- **LLM grading:** FinanceBench answers and citation support were graded by an LLM, checked against planted controls, not by hand.
- **FinanceBench run on a copy of retrieval:** it used an in-memory copy of the app's retrieval, not the deployed database, one run per question.
- **Not proven on real users:** the client brief is fictional, and the deployment is an invite-only pilot.
- **No per-user rate limits yet.** Invite-only access is the current cost control.

## Repo guide

| Path | What's there |
|---|---|
| [backend/app/](backend/app/) | FastAPI service: agent, retrieval, validator, API |
| [backend/evals/](backend/evals/) | Evaluation harness, question sets, and every run's results |
| [frontend/src/](frontend/src/) | React + TypeScript UI |
| [docs/client-brief.md](docs/client-brief.md) | The (fictional) client and the problem being solved |
| [docs/architecture.md](docs/architecture.md) | Design notes |
| [docs/improvements.md](docs/improvements.md) | Every iteration: what changed, how it was measured |
| [docs/deploy-ec2.md](docs/deploy-ec2.md) | How it's deployed |

---

## Running it locally

You need [Python](https://www.python.org/downloads/) 3.12+, [uv](https://docs.astral.sh/uv/getting-started/installation/), [Node.js](https://nodejs.org/) 20+ and [pnpm](https://pnpm.io/installation), plus a [Supabase](https://supabase.com/) project and an [OpenAI API key](https://platform.openai.com/api-keys).

Setup guides:
1. [Supabase](docs/guides/supabase-setup.md)
2. [Backend](docs/guides/backend-setup.md)
3. [Frontend](docs/guides/frontend-setup.md)

```bash
# backend
cd backend && uv run alembic upgrade head && uv run python -m app.main

# frontend (in a second terminal)
cd frontend && pnpm install && pnpm dev
```

To fetch the sample filings from SEC EDGAR, set `USER_AGENT` at the top of `data/download.py`, then run `uv run data/download.py`. Downloaded files are gitignored.

Tests: `cd backend && uv run pytest -m "not integration"`.
