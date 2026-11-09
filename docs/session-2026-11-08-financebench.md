# Session notes: 2026-11-08, PDF plan, FinanceBench and the calculation validator

What we did today, where everything stands, and how to pick up tomorrow. The measured details for each step are in `docs/improvements.md`, entries 15–20.

## Pick up here

1. **Restart the PDF conversion.** It stopped when the computer turned off: 27 of 84 PDFs were done. Rerunning skips finished files. Run it from the repo root:

   ```sh
   todo=$(for f in data/financebench/pdfs/*.pdf; do n=$(basename "$f" .pdf); [ -f "data/financebench/gate/$n.json" ] || echo "$n"; done)
   echo "$todo" | xargs -P 3 -I{} sh -c 'backend/.venv/Scripts/python.exe -I data/financebench_gate.py convert "{}" 2>/dev/null | grep "^{"'
   ```

   - About 4 hours for the rest, 3 at a time; the PC is busy while it runs.
   - First, delete any `data/financebench/gate/*.json` file that is empty or truncated. A file being written at shutdown could be cut off.

2. **Check the three prompt edits** (committed today but **not yet dev-tested**, see below). Run the dev regression from `backend/`:

   ```sh
   uv run python -m evals.eval_answers --split dev --runs 3 --yes
   ```

   Keep them if dev stays at or above 54/56 questions correct on all 3 runs, with 0 wrongly refused. Otherwise, revert them.

3. **Decide the open questions** (below), then run all 150 FinanceBench questions once the conversion finishes.

## What we did

### 1. Planned private PDF uploads (`docs/pdf-uploads-plan.md`, v5)

- **Docling, not pypdf.** It's the same chunker the corpus uses, and it passed the table test below.
- **One Fargate task per upload**, not an always-on worker: $0 when idle, about a cent per upload.
- **Two stages:**
  - **Stage 1 (FinanceBench, local only, about 4.75 days):** migration, owner-scoped search, `search_documents`, `ingest_pdf`.
  - **Stage 2 (users and cloud, about 4.5 days):** upload API, Storage, Fargate, caps, worker lockdown, UI.
- **Decisions:**
  - Daily caps of 50 questions and 20 uploads per user. Evals call `answer()` directly, so they're exempt.
  - The upload worker gets a restricted database role and signed links, not the `service_role` key. You chose to keep this even though users are trusted.
- **Sign-ups are still open** (`AuthPage.tsx` calls `signUp`).

### 2. Phase 0: the Docling table test (passed)

- **16/16** sampled table figures sat under the right period column, and **0 of 4,043** table rows had broken cells. A split table repeats its header row in the next chunk.
- **The set:** 84 PDFs, 32 companies, 12,013 pages. The largest is PepsiCo FY2021 (549 pages, 794 chunks, 12 minutes, 6.4 GB peak).
- **The page cap went from 300 to 660**, since 4 FinanceBench PDFs exceed 300 pages.

### 3. A FinanceBench test harness, with no database or app changes

- `backend/evals/financebench.py` keeps the chunks in memory and uses the app's model, output type and grounding validator.
- The prompt swaps the five-company rule for a list of documents and a `document` filter.
- **Flags:** `--model`, `--documents`, `--limit`. Results go to `backend/evals/runs/financebench-preview-*.jsonl`, with a `_grading.csv` that has `correct` (the official key) and `adjudicated` columns.
- **It's a preview, not the real FinanceBench score:** in-memory search, no stemming, and only some of the documents.

### 4. Fixed how the validator checks arithmetic

- **The problem:** the validator rejected correct calculations (a three-figure sum, a remainder like 10% of $700M) and passed wrong ratios (1.9x when the answer was 1.57x).
- **The fix:**
  - Answers now carry their working in `DraftAnswer.calculations`.
  - Code evaluates each expression with an `ast` whitelist, using only numbers from the cited quotes, plus free constants (1–12, 100, 360, 365).
  - Ratios must be calculated or stated in a source.
  - A rejection tells the model the true result.
- **Checked:** dev 167/168 runs (55/56 questions), 0 of 2,425 stored public answers affected, 277 tests passing.

### 5. Reviewed your "financial quantitative reasoning" prompt idea with 3 AI engineers

- **The consensus:** most of the draft was already covered, and its response format would break the Style rules and the validator. The gap is reading the question, not doing the math.
- **Three short edits instead** (`instructions.md`):
  - **Line 38:** never use a related figure in place of the one asked for, including calculation inputs.
  - **Line 42 (new):** answer the quantity asked for; "what's left" means the remainder. The example uses purchase commitments, deliberately unlike any FinanceBench question.
  - **Line 46:** check that any comparison you state matches your figures.
- **Result on Pfizer's remainder question:** `gpt-5.4` got about $70M 3/3 times with the edits; mini got it 0/3 times.

### 6. Gold answers we checked by hand

| Question | Verdict |
|---|---|
| MGM interest coverage (`01911`) | **The gold is right.** Adjusted EBITDAR − rent − D&A = −1,935,362 thousand, which is negative, so the coverage is 0. The model's 5.88x (on EBITDAR) is wrong |
| Pfizer remaining Upjohn cost (`00283`) | **The gold is wrong.** 77.78 = 700 / 0.9 − 700 misreads the sentence. The right answer is about $70M |
| Pfizer spinning off a segment (`02419`) | **The gold is wrong.** The 10-Q says the spin-off was completed in November 2020 |

## Results so far (28 FinanceBench questions, one run each)

| Batch | `gpt-5.4-mini` | `gpt-5.4` |
|---|---|---|
| 1: AMD, MGM, PepsiCo, Pfizer (tuned on) | baseline **9/14 (64%)**, 10 adjudicated | 10/14, 12 adjudicated |
| 2: 3M, Activision, Adobe (not tuned on) | 10/14 | 9/14 |
| **Total** | **19/28 (68%), 20 adjudicated** | **19/28 (68%), 21 adjudicated** |

- **Against bare gpt-5.4 (closed book, the question only):** 10/28 (36%), 11 adjudicated, with invented figures in 12 of 28 answers. **The system adds +9 questions, 36% → 68%,** mostly on questions that need a figure from the filing (2/12 bare vs 8/12 with the system). Run `financebench-closedbook-20261109-070508`; `improvements.md` entry 21.
- **Search is not the problem:** the right evidence page was retrieved for 52 of the 56 answers across both models' latest runs.
- **The misses are reasoning:** wrong inputs (a quick ratio without receivables), ignored qualifiers ("exclude M&A"), backwards comparisons, total vs remainder.
- **The models tie on 28 questions.** Noise is larger than the gap: 3 of 14 answers flipped between identical runs. Settle it with 3 runs on the full 150.

## Committed and uncommitted (branch `prior-year-fallback`)

- **Committed today:** 984a636, 26bc334, 556b2fb, 9b5650f, f760b66, 3fd0362, 61e917d, plus the prompt edits and these notes.
- **The three prompt edits are committed but not dev-tested.** To undo them, revert that commit (`git log -- backend/app/assistant/instructions.md`).
- **`docs/resume-bullets.md`** has your own uncommitted change, which I haven't touched.
- **Not in git:** `data/financebench/` (PDFs, questions, converted chunks, embeddings). The repo names no license, so it's gitignored.

## Open questions for you

1. **Answering model:** mini or `gpt-5.4`. They're tied so far; `gpt-5.4` is about 2× slower and pricier per token.
2. **Grading 150 answers:** Claude grades them, or an OpenAI judge model calibrated against the 98 answers Claude has already graded (7 runs × 14).
3. **A FinanceBench dev/test split by company:** dev about 50 questions, including the 7 companies already seen; test about 100, run once on frozen code.
4. **Whether to write the 6–10 "remaining"-type probe questions** from your own 10-Ks, to test the prompt edits properly.

## Known gaps, not fixed yet

- **Thousands vs millions:** the validator assumes filing tables are in millions. MGM and Adobe report in thousands, so a correct "$594.954 million" for 594,954 thousand gets rejected. This caused MGM's grounding failure.
- **Loose percent check:** a percent stated without a calculation passes if any number in the passage matches. This let Activision's wrong 1.8% through.
- **PDF chunks keep page headers and footers.** The corpus path strips them; the PDF path doesn't.
- **The validator doesn't check input choice:** for example, a quick ratio that leaves out receivables.
- **The harness can't run `--runs 3` yet.**
