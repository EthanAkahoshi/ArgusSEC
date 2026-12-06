# ArgusSEC: Document Copilot

**An AI research assistant that answers questions about SEC filings and your own PDFs, with every figure cited to the exact passage it came from.**

Ask *"How did Microsoft's cloud revenue change from 2022 to 2024?"* and it searches the filings, reads the relevant passages, does the arithmetic, and streams back an answer where each number links to its quoted source. When the answer compares figures, it offers a chart built only from cited numbers. If it can't verify an answer against the filings, it says so instead of guessing.

**Live:** [argus.argussec.org](https://argus.argussec.org). It's invite-only; demo access is available on request.

**Stack:** Python · FastAPI · PydanticAI · React · TypeScript · PostgreSQL (pgvector + full-text search) · Supabase · OpenAI · Docker · AWS EC2

![Apple's net sales for five fiscal years with numbered citations and a column chart; the source panel shows the original FY2023 10-K income statement with the Total net sales row highlighted](docs/images/source-page-highlight.png)
*Each numbered chip is a citation. Clicking one opens the original filing page, scrolled to the quoted row and highlighted. The chart is built only from cited figures.*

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
| **Input tokens per answer** (dev questions, same change) | **−13%** (12,310 → 10,702 mean), so each answer costs less as well as arriving sooner |

**More accurate, faster and cheaper at once.** The latency and token rows come from the same set of changes that raised dev accuracy from 90% to 96–100%: p95 latency fell 31% and input tokens per answer fell 13% while answers got more accurate. Usually one of those is traded for another. The token cut is about twice the run-to-run noise (identical code varied by ~6%), so it's a real but modest saving, a side effect of the accuracy work rather than a dedicated cost optimization.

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

## Features

- **Cited answers:** every figure carries a numbered source; hovering shows the quote, clicking opens it.
- **The original page, highlighted:** the source panel shows the real 10-K page (or PDF page) scrolled to the quote, with the quoted table row or paragraph highlighted. Matching was checked on all 25 filings: 500/500 sampled figure rows and 494/500 sentences found.
- **Verified charts:** answers that compare figures offer a column chart. A chart is kept only if every bar's value is written in the quote it cites; otherwise it's dropped and the answer stands on its own.
- **Your own PDFs, private to you:** upload any text-based PDF; it's extracted page by page, chunked, embedded, and searched alongside the filings. Only the uploader can search, read, cite or download it.
- **Projects:** group chats, keep notes, and pin passages and whole charts from answers; pins survive deleting the chat.
- **Readable figures:** amounts are stated in billions ($16.4 billion) and lists of figures render as a card grouped by company. The validator still checks them against the filing's own millions.

## Screenshots

| Start screen | A project with notes, pinned passages and a pinned chart |
|---|---|
| ![Start screen with suggested questions and the covered filings](docs/images/home.png) | ![A project page with notes, its chat, two pinned passages from Apple's 10-Ks and a pinned chart comparing Amazon and NVIDIA revenue in billions](docs/images/project-pinned.png) |

| Cross-company comparison, checked against the filing | Says so when the filings can't answer |
|---|---|
| ![Amazon and NVIDIA net sales and operating expenses for FY2024 and FY2025 in billions, each cited; the source panel highlights the Consolidated net sales and operating expenses rows in Amazon's FY2025 10-K](docs/images/figures-and-source.png) | ![Asked for Tesla's employee count, the assistant explains the filings cover Apple, Amazon, Alphabet, Microsoft and NVIDIA, not Tesla, instead of guessing](docs/images/refusal.png) |

| An earlier answer: risk factors across five companies |
|---|
| ![An answer comparing risk factors across five companies, with numbered citations; the source panel shows the quoted sentence highlighted in Apple's FY2025 10-K](docs/images/answer-with-sources.png) |

## How it works

```mermaid
flowchart LR
    U[Analyst in browser] -->|question| FE[React app]
    U -->|upload PDF| FE
    FE -->|PDF| ING[Extract per page, chunk, embed]
    ING --> PG
    FE -->|streaming request| API[FastAPI]
    API --> AG[PydanticAI agent]
    AG -->|search / read| R[Hybrid retrieval]
    R --> PG[(Postgres: pgvector + full-text, 25 shared 10-Ks + each user's private PDFs)]
    AG -->|draft answer| V{Citation validator}
    V -->|rejected, with reason| AG
    V -->|verified| API
    API -->|answer + citations| FE
```

Shared corpus: 25 annual reports (10-Ks) from Apple, Microsoft, NVIDIA, Amazon and Alphabet, fiscal years 2021–2025, split into 4,365 passages. Each user can add private PDFs on top.

## Engineering

- **Full stack:** streaming chat API, user accounts (Supabase Auth), private projects with notes and pinned passages and charts, a database schema with migrations (Alembic), and a React UI with a source panel showing each quote on the original page.
- **Per-user document isolation:** one SQL filter decides which documents a user may read, and every path to document text uses it (vector search, BM25, the agent's read tools, pins). Supabase row-level security enforces the same rule underneath, so another user's PDF reads as unknown even by id.
- **Safe uploads:** 20 MB / 300-page caps, PDF signature check, encrypted and scanned PDFs refused, extraction in a separate process with a timeout, files stored under random ids outside the web root and served only to their owner.
- **Tests:** about 465 pytest tests, plus ruff linting.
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
- **No per-user limit on questions yet.** Uploads have daily and total caps; invite-only access is the main cost control.
- **PDF extraction is text-only:** tables lose their structure and scanned PDFs (no text layer) aren't supported, since OCR doesn't fit the small server.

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

PDF uploads need `UPLOADS_DIR` set in `backend/.env` (a folder the API can write to).

Tests: `cd backend && uv run pytest -m "not integration"`.
