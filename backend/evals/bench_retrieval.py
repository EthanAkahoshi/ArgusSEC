"""Retrieval benchmark on the current code: vector only, BM25 only, hybrid RRF, and the production path.

Costs only query embeddings (cached in evals/runs/embeddings.pkl after the first run). No chat model.

Run from backend/:
  uv run python -m evals.bench_retrieval
  uv run python -m evals.bench_retrieval --note "laptop, nothing else running"

Two fixed query sets, so results stay comparable across commits:
  replay  every search the agent logged in REPLAY_RUNS (the set behind the 849-pair ablation),
          with the ticker, years and previous-year fallback the agent passed
  gold    each dev question's text, once per evidence item, filtered to its ticker and years

A pair is (search, evidence item); its rank is the first passage holding that evidence (evals.gold).
Each pair has one target, so average precision equals reciprocal rank and MAP equals MRR; MAP isn't
reported separately. "production" is retriever.search itself (k=8, year balancing, fallback slots).

Writes evals/runs/retrieval-<stamp>.json: meta, metrics, latency and every pair's rank. Never overwrites.
"""

import argparse
import asyncio
import json
import math
import pickle
import statistics
import sys
import time
from datetime import UTC, datetime

import tiktoken
from openai import AsyncOpenAI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.assistant.agent import SEARCH_K, covered_years
from app.config import settings
from app.filings.corpus import first_year
from app.retrieval import retriever
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import fetch_passages, keyword_search, semantic_search
from evals.eval_answers import RUNS_DIR, environment, git_state, percentile
from evals.gold import evidence_rank, load_gold, mean, wilson

REPLAY_RUNS = [RUNS_DIR / f"dev-20261108-{t}.jsonl" for t in ("040050", "065626", "071244", "072726", "073636")]
EMBEDDINGS = RUNS_DIR / "embeddings.pkl"
DEPTH = 20
KS = (1, 3, 5, 8, 10, 20)
CONFIGS = ("vector", "bm25", "hybrid_rrf", "production")


def replay_items(gold: dict) -> list[dict]:
    """The agent's logged searches as retriever.search received them (as in scratch/replay_bm25.py)."""
    items = []
    for path in REPLAY_RUNS:
        for line in path.read_text(encoding="utf-8").splitlines()[1:]:
            record = json.loads(line)
            question = gold.get(record["question_id"])
            if not question or not question.evidence:
                continue
            searched = set()
            for search in record["searches"]:
                years = search.get("fiscal_years")
                if years:
                    years, _ = covered_years(years)
                    if not years:
                        continue
                earlier = None
                if years:
                    key = (search["ticker"], tuple(sorted(set(years))))
                    repeat = key in searched
                    searched.add(key)
                    previous = min(years) - 1
                    earlier = [previous] if repeat and previous >= first_year() else None
                tickers = [search["ticker"]] if search.get("ticker") else None
                evidence = [e for e in question.evidence if not tickers or e.ticker in tickers]
                if evidence:
                    items.append(item(question.id, search["query"], tickers, years or None, earlier, evidence, path.stem))
    return items


def gold_items(questions: list) -> list[dict]:
    return [
        item(q.id, q.question, [e.ticker], e.fiscal_years, None, [e], "gold")
        for q in questions
        for e in q.evidence
    ]


def item(question_id, query, tickers, years, earlier, evidence, source) -> dict:
    return {
        "question_id": question_id, "query": query, "tickers": tickers, "years": years,
        "earlier": earlier, "evidence": evidence, "source": source,
    }


def search_key(entry: dict) -> tuple:
    searched = sorted({*(entry["years"] or []), *(entry["earlier"] or [])}) or None
    return entry["query"], tuple(entry["tickers"] or ()), tuple(searched) if searched else None


def production_key(entry: dict) -> tuple:
    return entry["query"], tuple(entry["tickers"] or ()), tuple(entry["years"] or ()), tuple(entry["earlier"] or ())


async def embeddings_for(openai: AsyncOpenAI, queries: set[str]) -> dict[str, list[float]]:
    cache = pickle.loads(EMBEDDINGS.read_bytes()) if EMBEDDINGS.exists() else {}
    model = settings.OPENAI_EMBEDDING_MODEL, settings.OPENAI_EMBEDDING_DIMENSIONS
    if cache.get("model") != model:
        cache = {"model": model}
    for query in queries - cache.keys():
        cache[query] = await retriever.embed_query(openai, query)
    EMBEDDINGS.write_bytes(pickle.dumps(cache))
    return cache


def ranks(entry: dict, passages: list) -> list[int | None]:
    return [evidence_rank(evidence, passages) for evidence in entry["evidence"]]


def relevant(entry: dict, passage) -> bool:
    return any(evidence_rank(evidence, [passage]) for evidence in entry["evidence"])


def metrics(entries: list[dict], results: list[list], ks: tuple[int, ...]) -> dict:
    pairs = [r for entry, passages in zip(entries, results) for r in ranks(entry, passages)]
    found = lambda r, k: r is not None and r <= k
    out = {"searches": len(entries), "pairs": len(pairs)}
    for k in ks:
        hits = sum(found(r, k) for r in pairs)
        low, high = wilson(hits, len(pairs))
        out[f"recall@{k}"] = {"hits": hits, "value": round(hits / len(pairs), 4), "ci95": [round(low, 4), round(high, 4)]}
        out[f"hit_rate@{k}"] = round(mean([
            any(found(r, k) for r in ranks(entry, passages)) for entry, passages in zip(entries, results)
        ]), 4)
        out[f"precision@{k}"] = round(mean([
            sum(relevant(entry, p) for p in passages[:k]) / k for entry, passages in zip(entries, results)
        ]), 4)
        out[f"ndcg@{k}"] = round(mean([1 / math.log2(r + 1) if found(r, k) else 0 for r in pairs]), 4)
    out["mrr@8"] = round(mean([1 / r if found(r, 8) else 0 for r in pairs]), 4)
    return out


def spread(values: list[float]) -> dict:
    return {
        "n": len(values),
        "p50": round(percentile(values, 0.5), 1),
        "p95": round(percentile(values, 0.95), 1),
        "p99": round(percentile(values, 0.99), 1),
        "max": round(max(values), 1),
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--note", default="", help="conditions worth recording, e.g. other load on the machine")
    args = parser.parse_args()

    dev = load_gold("dev")
    gold = {q.id: q for q in dev}
    entries = {"replay": replay_items(gold), "gold": gold_items([q for q in dev if q.evidence])}
    every = entries["replay"] + entries["gold"]
    keys = list(dict.fromkeys(search_key(e) for e in every))
    production_keys = list(dict.fromkeys(production_key(e) for e in every))
    print(f"{len(entries['replay'])} replay searches, {len(entries['gold'])} gold searches; "
          f"{len(keys)} unique rankings, {len(production_keys)} unique production searches")

    engine = create_async_engine(settings.sqlalchemy_database_url)
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    try:
        embeddings = await embeddings_for(openai, {key[0] for key in keys})
        async with engine.connect() as connection:
            await keyword_search(connection, "warm up", 1)  # loads BM25 corpus stats, so timings are per search
            corpus = (await connection.execute(text(
                "select (select count(*) from source_documents), (select count(*) from document_chunks)"
            ))).one()

        lists, ms = {}, {"vector_db": [], "bm25_db": [], "production_end_to_end": []}
        for query, tickers, years in keys:
            tickers_, years_ = list(tickers) or None, list(years) if years else None
            async with engine.connect() as connection:
                start = time.perf_counter()
                vector = await semantic_search(connection, embeddings[query], retriever.CANDIDATE_K, tickers_, years_)
                middle = time.perf_counter()
                keyword = await keyword_search(connection, query, retriever.CANDIDATE_K, tickers_, years_)
                ms["vector_db"].append((middle - start) * 1000)
                ms["bm25_db"].append((time.perf_counter() - middle) * 1000)
            fused = [chunk_id for chunk_id, _ in reciprocal_rank_fusion([vector, keyword])]
            lists[(query, tickers, years)] = {"vector": vector, "bm25": keyword, "hybrid_rrf": fused}

        # The real code path, timed as the agent pays for it: live query embedding plus both searches.
        production = {}
        for query, tickers, years, earlier in production_keys:
            start = time.perf_counter()
            production[(query, tickers, years, earlier)] = await retriever.search(
                engine, openai, query, list(tickers) or None, list(years) or None, k=SEARCH_K,
                earlier_years=list(earlier) or None,
            )
            ms["production_end_to_end"].append((time.perf_counter() - start) * 1000)

        ids = {i for ranked in lists.values() for ids_ in ranked.values() for i in ids_[:DEPTH]}
        async with engine.connect() as connection:
            passages = {p.chunk_id: p for p in await fetch_passages(connection, list(ids))}
    finally:
        await engine.dispose()

    encoding = tiktoken.get_encoding("o200k_base")
    report = {"meta": {
        "benchmark": "retrieval",
        "code": git_state(),
        **environment(),
        "note": args.note,
        "corpus": {"documents": corpus[0], "chunks": corpus[1]},
        "replay_runs": [p.stem for p in REPLAY_RUNS],
        "gold_split": "dev",
        "depth": DEPTH,
    }, "metrics": {}, "latency_ms": {name: spread(values) for name, values in ms.items()}, "pairs": []}

    for name, group in entries.items():
        results = {}
        for config in CONFIGS[:3]:
            results[config] = [
                [passages[i] for i in lists[search_key(e)][config][:DEPTH]] for e in group
            ]
        results["production"] = [production[production_key(e)] for e in group]
        report["metrics"][name] = {
            config: metrics(group, results[config], KS if config != "production" else (1, 3, 5, 8))
            for config in CONFIGS
        }
        tokens = [len(encoding.encode("\n\n".join(p.content for p in r))) for r in results["production"]]
        report["metrics"][name]["production_passage_tokens"] = {
            "median": statistics.median(tokens), "mean": round(mean(tokens)), "passages_per_search": round(
                mean([len(r) for r in results["production"]]), 2)
        }
        for index, entry in enumerate(group):
            for n, evidence in enumerate(entry["evidence"]):
                report["pairs"].append({
                    "set": name, "source": entry["source"], "question_id": entry["question_id"],
                    "query": entry["query"], "evidence": n,
                    "rank": {c: evidence_rank(evidence, results[c][index]) for c in CONFIGS},
                })

    RUNS_DIR.mkdir(exist_ok=True)
    path = RUNS_DIR / f"retrieval-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}.json"
    path.write_text(json.dumps(report, indent=1, default=str) + "\n", encoding="utf-8")
    print_report(report)
    print(f"\nwrote {path}")


def print_report(report: dict) -> None:
    for name, by_config in report["metrics"].items():
        print(f"\n{name}:")
        print(f"  {'config':<11}" + "".join(f"{'R@' + str(k):>8}" for k in KS) + "     MRR@8  nDCG@8   P@8   pairs")
        for config in CONFIGS:
            m = by_config[config]
            recalls = "".join(
                f"{m[f'recall@{k}']['value']:>8.3f}" if f"recall@{k}" in m else f"{'':>8}" for k in KS
            )
            print(f"  {config:<11}{recalls}   {m['mrr@8']:.3f}   {m['ndcg@8']:.3f}  {m['precision@8']:.3f}  {m['pairs']}")
        print(f"  production passage tokens per search: {by_config['production_passage_tokens']}")
    print("\nlatency ms:", json.dumps(report["latency_ms"]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # psycopg's async mode can't run on Windows' default ProactorEventLoop.
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
