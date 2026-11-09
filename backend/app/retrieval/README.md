# Retrieval

Hybrid search over `document_chunks`. A question goes in, and the best-matching filing passages come out with the metadata a citation needs.

Semantic search finds passages that mean the same thing as the question. Keyword search finds exact terms such as product names. Each one catches things the other misses, so we run both and merge the rankings in Python.

## Pipeline

```mermaid
flowchart TD
    Q["Query + optional ticker / fiscal year filters"]

    Q --> E["Embed query<br/>text-embedding-3-small"]
    E --> S["Semantic search<br/>pgvector cosine distance, HNSW index"]

    Q --> T["Clean query<br/>drop filtered years and company names, OR the stemmed terms"]
    T --> K["Keyword search<br/>Postgres full-text match,<br/>ranked by exact phrase, all words, then BM25"]

    S -->|"top 50 chunk IDs"| F["Reciprocal Rank Fusion"]
    K -->|"top 50 chunk IDs"| F

    F -->|"top 8 chunk IDs"| P["Fetch passages<br/>chunk text + filing metadata"]
    P --> R["list of SourcePassage, best first"]
```

1. **Run both searches at once.** `hybrid_ids` runs them concurrently, each on its own database connection. Both apply the same filters.
2. **Semantic search.** The query is embedded, then chunks are ordered by cosine distance to it.
3. **Keyword search.** "Fiscal" and "year" are always removed. Years are removed when a `fiscal_years` filter is set, because years like 2024 appear in almost every financial table and swamp the ranking, and company names are removed when a `tickers` filter is set. Other numbers stay, because they name things, such as Section 301 or 401(k). The remaining terms are stemmed and OR'd, so a chunk only needs to match some of them. Chunks containing the whole query as a phrase come first, then chunks containing every word, then the rest, and BM25 orders each group. BM25 gives rare words more weight and normalizes for passage length; `ts_rank_cd`, which it replaced, treats every word the same. Scores are computed in Python from term counts in the stored `search_vector`, using corpus-wide statistics (how many chunks contain each word, average chunk length) loaded once per process.
4. **Fuse.** Each chunk scores `1 / (10 + rank)` per list, and the scores are added. Only rank is used, because cosine distance and BM25 scores aren't on the same scale. A chunk ranked well in both lists beats one that tops only one list, but a chunk near the top of one list still beats chunks both lists only rank mid-way.
5. **Fetch passages.** The top chunk IDs are turned into `SourcePassage` objects, keeping the fused order.

Use `neighbors` afterwards to read the chunks around a result, in reading order, from the same filing.

## Files

| File | What it does |
| ---- | ------------ |
| `retriever.py` | Entry points: `search`, `neighbors`, `hybrid_ids`, `embed_query` |
| `queries.py` | The SQL queries and the `SourcePassage` model |
| `fusion.py` | `reciprocal_rank_fusion` |
| `bm25.py` | BM25 scoring and the keyword ranking order |

## Default settings

| Setting | Default | Where | What it does |
| ------- | ------- | ----- | ------------ |
| `k` | 8 | `search()` argument | Passages returned after fusion |
| `CANDIDATE_K` | 50 | `retriever.py` | Chunks each search passes to fusion. `search()` always uses this value; only `hybrid_ids()` takes a `candidate_k` argument |
| `RRF_K` | 10 | `fusion.py` | Smoothing constant in the fusion score. Higher values flatten the gap between top ranks; the paper's 60 buried answers only one search ranked near the top |
| `K1` / `B` | 1.2 / 0.75 | `bm25.py` | BM25 settings (Lucene defaults). `K1` caps how much repeating a word helps; `B` sets how much long passages are penalized |
| `HNSW_EF_SEARCH` | 100 | `queries.py` | Rows the vector index scan considers. It must stay above `CANDIDATE_K`, because the pgvector default of 40 would cap results at 40 |
| `hnsw.iterative_scan` | `strict_order` | `queries.py` | Filters run after the index scan, so the scan keeps going until enough rows survive them, while staying in exact distance order |
| `before` / `after` | 1 / 1 | `neighbors()` arguments | Chunks to read on each side of the target chunk |
| `tickers` / `fiscal_years` | `None` | Search arguments | Optional filters. `None` or an empty list means no filter |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | `app/config.py` | Must match the model used at ingestion |
| `OPENAI_EMBEDDING_DIMENSIONS` | 1536 | `app/config.py` | Must match the `vector` column size |
| Full-text language | `english` | `queries.py`, chunk `search_vector` column | Stemming and stop words. The query and the column must use the same language |

The two `hnsw` settings use `set local`, so they last only for that transaction and don't leak to pooled connections.

## Behaviour to know about

- **Years belong in the filter.** With a `fiscal_years` filter, years in the question are dropped from keyword search, so "2024" in the text only matters without the filter. Other numbers, such as H100 or 401(k), are always kept.
- **BM25 statistics load once per process.** Restart the backend after re-ingesting, or word frequencies and average length describe the old chunks.
- **One search won't cover several companies.** Unfiltered results can all come from one filing, so multi-company questions need one filtered search per company. That's the agent's job.
- **Keyword search can return fewer than 50.** It only returns chunks containing at least one query term, and can return none. Fusion still works with whatever semantic search found.
- **`page` can be `None`.** GOOGL FY2023–25 filings have no page footers, so cite the section instead.
- **Fewer than `k` results are possible.** `fetch_passages` drops IDs that no longer exist, and `neighbors` returns an empty list for an unknown ID.

## Try it

Compare semantic, keyword and hybrid results side by side from `backend/`. This calls the OpenAI embeddings API and needs a working `.env`.

```bash
uv run python -m evals.check_retrieval                                    # the 10 client brief questions
uv run python -m evals.check_retrieval "Data Center demand" --ticker NVDA --year 2025
```
