# Retrieval

Hybrid search over `document_chunks`. A question goes in, and the best-matching filing passages come out with the metadata a citation needs.

Semantic search finds passages that mean the same thing as the question. Keyword search finds exact terms such as product names. Each one catches things the other misses, so we run both and merge the rankings in Python.

## Pipeline

```mermaid
flowchart TD
    Q["Query + optional ticker / fiscal year filters"]

    Q --> E["Embed query<br/>text-embedding-3-small"]
    E --> S["Semantic search<br/>pgvector cosine distance, HNSW index"]

    Q --> T["Clean query<br/>drop standalone numbers, OR the stemmed terms"]
    T --> K["Keyword search<br/>Postgres full-text, ranked by ts_rank_cd"]

    S -->|"top 50 chunk IDs"| F["Reciprocal Rank Fusion"]
    K -->|"top 50 chunk IDs"| F

    F -->|"top 8 chunk IDs"| P["Fetch passages<br/>chunk text + filing metadata"]
    P --> R["list of SourcePassage, best first"]
```

1. **Run both searches at once.** `hybrid_ids` runs them concurrently, each on its own database connection. Both apply the same filters.
2. **Semantic search.** The query is embedded, then chunks are ordered by cosine distance to it.
3. **Keyword search.** Standalone numbers are removed, because years like 2024 appear in almost every financial table and swamp the ranking. The remaining terms are stemmed and OR'd, so a chunk only needs to match some of them. `ts_rank_cd` then ranks it by how well it matches.
4. **Fuse.** Each chunk scores `1 / (10 + rank)` per list, and the scores are added. Only rank is used, because cosine distance and `ts_rank_cd` aren't on the same scale. A chunk ranked well in both lists beats one that tops only one list, but a chunk near the top of one list still beats chunks both lists only rank mid-way.
5. **Fetch passages.** The top chunk IDs are turned into `SourcePassage` objects, keeping the fused order.

Use `neighbors` afterwards to read the chunks around a result, in reading order, from the same filing.

## Files

| File | What it does |
| ---- | ------------ |
| `retriever.py` | Entry points: `search`, `neighbors`, `hybrid_ids`, `embed_query` |
| `queries.py` | The SQL queries and the `SourcePassage` model |
| `fusion.py` | `reciprocal_rank_fusion` |

## Default settings

| Setting | Default | Where | What it does |
| ------- | ------- | ----- | ------------ |
| `k` | 8 | `search()` argument | Passages returned after fusion |
| `CANDIDATE_K` | 50 | `retriever.py` | Chunks each search passes to fusion. `search()` always uses this value; only `hybrid_ids()` takes a `candidate_k` argument |
| `RRF_K` | 10 | `fusion.py` | Smoothing constant in the fusion score. Higher values flatten the gap between top ranks; the paper's 60 buried answers only one search ranked near the top |
| `HNSW_EF_SEARCH` | 100 | `queries.py` | Rows the vector index scan considers. It must stay above `CANDIDATE_K`, because the pgvector default of 40 would cap results at 40 |
| `hnsw.iterative_scan` | `strict_order` | `queries.py` | Filters run after the index scan, so the scan keeps going until enough rows survive them, while staying in exact distance order |
| `before` / `after` | 1 / 1 | `neighbors()` arguments | Chunks to read on each side of the target chunk |
| `tickers` / `fiscal_years` | `None` | Search arguments | Optional filters. `None` or an empty list means no filter |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | `app/config.py` | Must match the model used at ingestion |
| `OPENAI_EMBEDDING_DIMENSIONS` | 1536 | `app/config.py` | Must match the `vector` column size |
| Full-text language | `english` | `queries.py`, chunk `search_vector` column | Stemming and stop words. The query and the column must use the same language |

The two `hnsw` settings use `set local`, so they last only for that transaction and don't leak to pooled connections.

## Behaviour to know about

- **Years belong in the filter.** Keyword search ignores standalone numbers, so "2024" in a question has no keyword effect. Pass `fiscal_years` instead. Names containing digits, such as H100, are kept.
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
