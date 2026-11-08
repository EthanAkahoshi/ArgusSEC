# BM25 keyword search: plan

Spec: `docs/handoff-bm25.md`. Why: `docs/improvements.md` entry 7. All code changes go in the worktree `Z:\Projects\RAG\document-copilot-main\document-copilot-bm25` (branch `bm25`), which already exists at `fae63ae`. The app code there is the locked `dc96e7c` code.

## 0. Pre-check: does `search_vector` keep positions? Yes

`search_vector` is declared as `Computed("to_tsvector('english', content)", persisted=True)` in both `backend/app/database/models/document_chunk.py` and `backend/alembic/versions/2026_11_02_1821-5dc0d4a6fdf3_initial_schema.py`. There is no `strip()` and no later migration changes it, so every lexeme keeps its positions.

- Term frequency for a lexeme is `cardinality(positions)`.
- Passage length is the sum of those counts over all lexemes, which is the number of indexed words after stopwords are removed.
- **No schema change is needed.**

Two Postgres limits don't matter here: a lexeme stores at most 256 positions, and positions stop at 16,383. Chunks are capped by the ingest manifest's `max_tokens`, so they never get near either limit.

## 1. Design

### Formula

The formula is Lucene's BM25:

- `idf(n) = ln(1 + (N - n + 0.5) / (n + 0.5))`
- `score = Σ over query lexemes in the chunk of idf · tf·(k1+1) / (tf + k1·(1 - b + b·len/avg_len))`

The defaults, kept as module constants:

- **k1 = 1.2:** a repeated word keeps adding score, but each repeat adds less, and the total levels off at about 2.2 × idf.
- **b = 0.75:** standard length normalization.
- **Lucene's IDF form:** it never goes negative. Robertson's original form goes negative for words in more than half the chunks, so a chunk would score lower for containing a common query word.

**Pre-registered: no k1 or b sweep on dev.** Tuning them would mean fitting the dev set, and the gains would be inside the ±3 noise floor.

**Known risk:** table chunks contain many number lexemes, so they look long, and b = 0.75 counts that against them. If variant B loses table rows, b is the first suspect. Testing another b value would be a separate experiment.

### Corpus statistics

- Loaded once per process with two read-only queries, then kept in memory:
  - `select word, ndoc from ts_stat('select search_vector from document_chunks')` gives the document frequency of each lexeme.
  - `select count(*), avg((select sum(cardinality(positions)) from unnest(search_vector))) from document_chunks` gives N and the average length.
- 4,365 chunks makes this well under a second, and the result is a few MB.
- The stats are corpus-wide, not limited to the filtered ticker and years.
- The cache is a module-level variable in `queries.py`. It holds read-only corpus data, not shared app state; passing it through `app.state` would touch the agent, its deps and `main.py`.
- Code comment: `# shortcut: stats load once per process, so a re-ingest needs a restart; move to app.state if ingest ever runs in-process.`
- Two requests arriving at once on a cold start may both load it. That is harmless.

### Candidates come from SQL, scoring happens in Python

One query returns the candidates:

- Rows matching the current `or_tsquery(terms)` with the same `_filtered` ticker and year filters, so the candidates are exactly the set ranked today.
- For each candidate:
  - `id`
  - `length`
  - `tf`: a jsonb of `{lexeme: count}` for the query lexemes only
  - `phrase` and `all_words` booleans for the tiers in variant A

Python then scores and sorts the rows and keeps the top `k`.

- **Load:** a filtered search covers about 175 to 500 chunks, and an unfiltered one at most 4,365. Only small numbers cross the network, not whole tsvectors.
- **Latency:** the replay prints keyword-search milliseconds per variant to confirm it.
- **Query lexemes:** `tsvector_to_array(to_tsvector('english', terms))`. This uses the same parser and stemmer as `plainto_tsquery`, so it agrees with the match condition.

SQL sketch (SQLAlchemy 2.1, psycopg 3 decodes jsonb to `dict`):

```python
def bm25_candidates(terms: str, tickers: list[str] | None, fiscal_years: list[int] | None) -> Select:
    lexemes = func.tsvector_to_array(func.to_tsvector("english", terms))
    u = func.unnest(DocumentChunk.search_vector).table_valued("lexeme", "positions", "weights").alias("u")
    length = select(func.sum(func.cardinality(u.c.positions))).scalar_subquery()
    tf = (select(func.jsonb_object_agg(u.c.lexeme, func.cardinality(u.c.positions), type_=JSONB))
          .where(u.c.lexeme == any_(lexemes)).scalar_subquery())
    matches = DocumentChunk.search_vector.op("@@")
    return (
        _filtered(select(DocumentChunk.id, length.label("length"), tf.label("tf"),
                         matches(func.phraseto_tsquery("english", terms)).label("phrase"),
                         matches(func.plainto_tsquery("english", terms)).label("all_words")),
                  tickers, fiscal_years)
        .where(matches(or_tsquery(terms)))
        .order_by(DocumentChunk.id)  # BM25 ties (repeated boilerplate) rank the same every run
    )
```

If SQLAlchemy won't correlate the `unnest` subqueries, fall back to `literal_column("(select … from unnest(document_chunks.search_vector) u …)")` for those two columns. `tf` is never null, because every candidate matched at least one query lexeme.

**Config:** none. k1 and b are constants in `bm25.py`, and nothing goes in `app/config.py`.

## 2. Two variants, no feature flag

One ranking function with a `tiers` argument:

- **A (`tiers=True`):** sort by phrase match, then all-words match, then BM25. This is today's order with `ts_rank_cd` swapped for BM25.
- **B (`tiers=False`):** sort by BM25 only.

The replay script calls `bm25_keyword_search(..., tiers=True/False)` directly. Today's `keyword_search` is left untouched until the replay decides, and `retriever.py` isn't changed during the build.

**Wiring in the winner (lead, after the replay, only if a variant passes gate (a)):**

- Delete the old `keyword_search` in `queries.py`.
- Rename `bm25_keyword_search` to `keyword_search` and hard-code the winning order: drop `tiers`, the losing branch and its test.
- `retriever.hybrid_ids`, `evals/check_retrieval.py` and `evals/eval_retrieval.py` call it by that name, so they need no change.
- Update the `ts_rank_cd` mentions in the `or_tsquery` comment and in the `fusion.py` docstring.

## 3. Files, signatures and tests

**New: `backend/app/retrieval/bm25.py`** (pure, no I/O):

```python
K1 = 1.2
B = 0.75

@dataclass(frozen=True)
class CorpusStats:
    documents: int
    average_length: float
    document_frequency: dict[str, int]

def idf(document_frequency: int, documents: int) -> float: ...
def score(term_frequency: dict[str, int], length: int, stats: CorpusStats) -> float: ...
def rank(rows: Iterable[Any], stats: CorpusStats, tiers: bool) -> list[uuid.UUID]:
    """rows have .id .tf .length .phrase .all_words (SQLAlchemy Rows do). Best first.
    tiers=True sorts by (phrase, all_words, score); tiers=False by score alone."""
```

**New: `backend/tests/retrieval/test_bm25.py`** (no DB; plain asserts and `pytest.approx`, like `test_fusion.py`; stats are a realistic `CorpusStats(4365, 200.0, {...})`):

- `test_rare_word_outweighs_common_word`: a chunk with `{"addit": 1}` (df 40) beats one with `{"equip": 1}` (df 1500) at the same length. The entry-7 case. Also asserts that `idf` of a word in every chunk is still above 0.
- `test_longer_passage_scores_lower_for_the_same_counts`: lengths 100 > 200 > 800 for the same `tf`.
- `test_repeated_words_have_diminishing_returns`: s(1) < s(2) < s(3), s(2)-s(1) > s(3)-s(2), and s(1000) < idf·(K1+1).
- `test_tiers_keep_the_exact_phrase_on_top`: with `tiers=True`, a phrase-match row with a lower score ranks first. With `tiers=False`, the higher score wins. Rows are `SimpleNamespace`.

**Changed: `backend/app/retrieval/queries.py`.** Add:

```python
_stats: CorpusStats | None = None
async def corpus_stats(connection: AsyncConnection) -> CorpusStats: ...
def bm25_candidates(terms: str, tickers: list[str] | None, fiscal_years: list[int] | None) -> Select: ...
async def bm25_keyword_search(connection: AsyncConnection, query: str, k: int,
                              tickers: list[str] | None = None, fiscal_years: list[int] | None = None,
                              tiers: bool = True) -> list[uuid.UUID]:
    terms = keyword_terms(query, filtered_by_ticker=bool(tickers), filtered_by_year=bool(fiscal_years))
    stats = await corpus_stats(connection)
    rows = await connection.execute(bm25_candidates(terms, tickers, fiscal_years))
    return bm25.rank(rows, stats, tiers)[:k]
```

**Changed: `backend/tests/retrieval/test_queries.py`.** Add `test_bm25_candidates_read_counts_from_the_tsvector`. Compile without `literal_binds`, as the existing `or_tsquery` test does for REGCONFIG, and assert the SQL contains:

- `unnest(document_chunks.search_vector)`
- `cardinality(`
- `jsonb_object_agg(`
- `tsvector_to_array(to_tsvector(`
- `ORDER BY document_chunks.id`

Also check that the ticker and year filters appear only when they are passed.

**New: `backend/evals/scratch/replay_bm25.py`** (section 4), plus one line in `backend/evals/scratch/README.md`.

**Checks**, run from `..\document-copilot-bm25\backend`: `uv run pytest -q` and `uv run ruff check`. No new dependencies.

## 4. Replay setup (DB reads plus about 400 embeddings, under $0.01)

Script: `backend/evals/scratch/replay_bm25.py`, modelled on `replay.py` and `replay_year.py`. Run from `backend\` with `$env:PYTHONPATH='.'; uv run python evals/scratch/replay_bm25.py`. Keep the `SelectorEventLoop` line and the `stdout.reconfigure` line, because psycopg async needs the selector loop on Windows.

**Runs (hard-coded so the input can't change):** `dev-20261108-040050`, `-065626`, `-071244`, `-072726`, `-073636`. All are dev, 3 runs × 56 questions each, about 1,070 logged searches in total.

**Searches:** copy `searches()` from `replay.py` unchanged. It already re-derives `covered_years` and the earlier-year fallback. Keep only questions in `load_gold("dev")` that have evidence.

**For each unique key `(query, tickers, searched_years)`:**

- **Embedding:** fetch once and cache in `bm25_embeddings.pkl` next to the script. Don't commit it. `ids_cache.pkl` doesn't exist, so nothing stale gets reused.
- **Semantic:** `semantic_search(conn, emb, CANDIDATE_K, tickers, searched)`, run once and shared by all variants.
- **Keyword, three variants, each timed:**
  - `current`: `keyword_search`
  - `A`: `bm25_keyword_search(tiers=True)`
  - `B`: `bm25_keyword_search(tiers=False)`
- **Fusion:** `reciprocal_rank_fusion([sem, kw])` with `RRF_K = 10`, then the same `[:SEARCH_K]` or `retriever.balanced(...)` multi-year logic as `replay.py`.

**Metrics:** a pair is `(run_file, run, question_id, query, evidence_index)`, counted only when the evidence ticker is in the search's ticker filter, as in `replay.py`. The rank comes from `evidence_rank(evidence, result)`.

- **Found:** the rank is not None, meaning the evidence is in the top 8.
- **MRR:** the mean over pairs of 1/rank, with 0 when the evidence wasn't found.
- **Found by any search in its run:** the existing run-level metric.
- **Keyword-search time:** median and maximum milliseconds per variant.

**Output:**

```
variant  found  MRR  run-level  kw_ms_median/max  gained  lost
<question_id>  A: +g/-l  B: +g/-l     (only questions where either variant moved)
LOST <variant> <question_id> <run_file> run <n> "<query>" evidence <i> (current rank r)
```

A pair is gained when the variant found it and current didn't. It is lost when current found it and the variant didn't. The replay is deterministic, with no LLM involved, so a lost pair is real and not noise.

**Gate (a), from the handoff:** the variant finds at least as many pairs as current and loses none.

- If both variants pass, pick the one that finds more pairs, then the one with the higher MRR. If they tie, pick A, because it is closer to today's order.
- **If neither passes, stop:** skip the paid dev run, because rule (b) can't help. Log the result as rejected in `docs/improvements.md`.

**Optional sanity check (free):** run `explain_rank.py` on the entry-7 search "additions to property and equipment" (MSFT, FY2024). The cash flow statement should move up in the keyword ranking.

## 5. Team split

The two agents work in parallel in the worktree, and neither commits. The lead runs pytest and ruff, then commits once, which avoids `index.lock` clashes.

| | Agent 1: scoring | Agent 2: integration and replay |
|---|---|---|
| Owns | `backend/app/retrieval/bm25.py`, `backend/tests/retrieval/test_bm25.py` | `backend/app/retrieval/queries.py`, `backend/tests/retrieval/test_queries.py`, `backend/evals/scratch/replay_bm25.py`, `backend/evals/scratch/README.md` |
| Provides | `K1`, `B`, `CorpusStats(documents, average_length, document_frequency)`, `idf(df, n)`, `score(tf, length, stats)`, `rank(rows, stats, tiers)` | `corpus_stats(conn)`, `bm25_candidates(terms, tickers, years)`, `bm25_keyword_search(conn, query, k, tickers, years, tiers=True)` |
| Must not touch | anything else | `bm25.py`, `retriever.py`, `fusion.py`, `agent.py` |

**Interface contract:**

- Each row passed to `rank` has `.id: UUID`, `.tf: dict[str, int]` (query lexemes only, never empty), `.length: int`, `.phrase: bool` and `.all_words: bool`.
- `rank` returns ids best first and does not truncate.
- `CorpusStats` is built only by `corpus_stats`.

**Lead, after both agents finish:**

1. Run pytest and ruff, then commit.
2. Run the replay. It reads the DB and pays for embeddings, both of which the handoff permits.
3. Apply gate (a).
4. Wire in the winner (section 2), run the tests again and commit.
5. Run the full dev run: `uv run python -m evals.eval_answers --split dev --runs 3 --yes`.
6. Apply rule (b) against `dev-20261108-073636`.
7. Log the result in `docs/improvements.md`.
8. Merge or leave the branch as a record, then `git worktree remove ..\document-copilot-bm25`.

Never run `test` or `test2`.

## Not yet verified

The planning agent only read files. The SQLAlchemy sketch, in particular the correlated `unnest` subqueries, has not been compiled or run yet. Agent 2 confirms it with a compile test and one read-only query. If variant B drops table rows, b = 0.75 is the likely cause, and this plan doesn't try to fix it.
