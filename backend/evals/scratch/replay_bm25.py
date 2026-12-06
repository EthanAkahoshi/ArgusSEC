# Historical: ran at 75272e0; bm25_keyword_search/tiers and the old ts_rank_cd keyword_search were removed when A was adopted.
"""Replay every logged dev search with today's keyword ranking and BM25 variants A and B.

Usage: replay_bm25.py [max_searches]   (a limit is only for a quick sanity pass)
"""
import asyncio
import json
import pickle
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import create_async_engine

from app.assistant.agent import SEARCH_K, covered_years
from app.filings.corpus import first_year
from app.config import settings
from app.retrieval import retriever
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import (
    bm25_keyword_search,
    corpus_stats,
    fetch_passages,
    keyword_search,
    semantic_search,
)
from evals.gold import evidence_rank, load_gold

RUNS = [f"evals/runs/dev-20261108-{t}.jsonl" for t in ("040050", "065626", "071244", "072726", "073636")]
EMBEDDINGS = Path(__file__).parent / "bm25_embeddings.pkl"
VARIANTS = {
    "current": keyword_search,
    "A": lambda c, q, k, t, y: bm25_keyword_search(c, q, k, t, y, tiers=True),
    "B": lambda c, q, k, t, y: bm25_keyword_search(c, q, k, t, y, tiers=False),
}


def searches():
    """(question_id, run_file, run, query, tickers, fiscal_years, earlier) as the agent would pass them."""
    out = []
    for f in RUNS:
        for line in Path(f).read_text(encoding="utf-8").splitlines()[1:]:
            r = json.loads(line)
            searched = set()
            for s in r["searches"]:
                years = s.get("fiscal_years")
                if years:
                    years, _ = covered_years(years)
                    if not years:
                        continue
                earlier = None
                if years:
                    key = (s["ticker"], tuple(sorted(set(years))))
                    repeat = key in searched
                    searched.add(key)
                    prev = min(years) - 1
                    earlier = [prev] if repeat and prev >= first_year() else None
                tickers = [s["ticker"]] if s.get("ticker") else None
                out.append((r["question_id"], f, r["run"], s["query"], tickers, years or None, earlier))
    return out


def search_key(item):
    _, _, _, query, tickers, years, earlier = item
    return query, tuple(tickers or ()), tuple(sorted({*(years or []), *(earlier or [])})) or None


async def rankings(engine, openai, keys):
    """{key: (semantic ids, {variant: keyword ids})} and keyword-search milliseconds per variant."""
    embeddings = pickle.loads(EMBEDDINGS.read_bytes()) if EMBEDDINGS.exists() else {}
    for query in {query for query, _, _ in keys} - embeddings.keys():
        embeddings[query] = await retriever.embed_query(openai, query)
    EMBEDDINGS.write_bytes(pickle.dumps(embeddings))
    async with engine.connect() as c:
        await corpus_stats(c)  # load now so the timings below are per search
    ids, ms = {}, defaultdict(list)
    for key in keys:
        query, tickers, searched = key
        tickers, years = list(tickers) or None, list(searched) if searched else None
        async with engine.connect() as c:
            sem = await semantic_search(c, embeddings[query], retriever.CANDIDATE_K, tickers, years)
            kws = {}
            for name, search in VARIANTS.items():
                start = time.perf_counter()
                kws[name] = await search(c, query, retriever.CANDIDATE_K, tickers, years)
                ms[name].append((time.perf_counter() - start) * 1000)
        ids[key] = sem, kws
    return ids, ms


def evaluate(items, gold, ids, passages, name):
    """[((run_file, run, question_id, query, evidence_index), rank or None)] in item order."""
    out = []
    for item in items:
        qid, f, run, query, tickers, years, earlier = item
        key = search_key(item)
        searched = key[2]
        sem, kws = ids[key]
        fused = [i for i, _ in reciprocal_rank_fusion([sem, kws[name]])]
        multi = len(searched or []) > 1
        ps = [passages[i] for i in (fused if multi else fused[:SEARCH_K]) if i in passages]
        extra = retriever.EARLIER_SLOTS * len(set(earlier or []) - set(years or []))
        result = retriever.balanced(ps, years, SEARCH_K, extra) if multi else ps
        for n, ev in enumerate(gold[qid].evidence):
            if tickers and ev.ticker not in tickers:
                continue
            out.append(((f, run, qid, query, n), evidence_rank(ev, result)))
    return out


def moved(results, base):
    """Indexes of pairs gained and lost against the current ranking."""
    gained = [i for i, ((_, r), (_, b)) in enumerate(zip(results, base)) if r and not b]
    lost = [i for i, ((_, r), (_, b)) in enumerate(zip(results, base)) if b and not r]
    return gained, lost


async def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    gold = {q.id: q for q in load_gold("dev")}
    items = [s for s in searches() if s[0] in gold and gold[s[0]].evidence][:limit]
    keys = list(dict.fromkeys(search_key(s) for s in items))
    print(f"{len(items)} searches, {len(keys)} unique")
    engine = create_async_engine(settings.sqlalchemy_database_url)
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    ids, ms = await rankings(engine, openai, keys)
    allids = {i for sem, kws in ids.values() for i in (*sem, *(i for kw in kws.values() for i in kw))}
    async with engine.connect() as c:
        passages = {p.chunk_id: p for p in await fetch_passages(c, list(allids))}
    await engine.dispose()

    results = {name: evaluate(items, gold, ids, passages, name) for name in VARIANTS}
    base = results["current"]
    print("variant  found    MRR    run-level  kw_ms_median/max  gained  lost")
    for name, r in results.items():
        found = sum(rank is not None for _, rank in r)
        mrr = sum(1 / rank for _, rank in r if rank) / len(r)
        runs = defaultdict(bool)
        for (f, run, qid, _, n), rank in r:
            runs[(f, run, qid, n)] |= rank is not None
        gained, lost = moved(r, base)
        print(
            f"{name:<8} {found}/{len(r)}  {mrr:.3f}  {sum(runs.values())}/{len(runs)}"
            f"    {statistics.median(ms[name]):.0f}/{max(ms[name]):.0f}"
            f"            +{len(gained)}     -{len(lost)}"
        )

    per_question = defaultdict(lambda: {"A": [0, 0], "B": [0, 0]})
    for name in ("A", "B"):
        gained, lost = moved(results[name], base)
        for i in gained:
            per_question[base[i][0][2]][name][0] += 1
        for i in lost:
            per_question[base[i][0][2]][name][1] += 1
    print()
    for qid, counts in sorted(per_question.items()):
        print(f"{qid}  A: +{counts['A'][0]}/-{counts['A'][1]}  B: +{counts['B'][0]}/-{counts['B'][1]}")
    print()
    for name in ("A", "B"):
        for i in moved(results[name], base)[1]:
            (f, run, qid, query, n), rank = base[i]
            print(f'LOST {name} {qid} {Path(f).stem} run {run} "{query}" evidence {n} (current rank {rank})')


sys.stdout.reconfigure(encoding="utf-8", errors="replace")
asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
