"""Replay every logged dev search under fusion variants. Usage: replay.py [variant ...]"""
import asyncio
import json
import pickle
import sys
from pathlib import Path

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import create_async_engine

from app.assistant.agent import SEARCH_K, covered_years
from app.filings.corpus import first_year
from app.config import settings
from app.retrieval import retriever
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import fetch_passages
from evals.gold import evidence_rank, load_gold

RUNS = ["evals/runs/dev-20261108-065626.jsonl", "evals/runs/dev-20261108-040050.jsonl"]
CACHE = Path(__file__).parent / "ids_cache.pkl"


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


def fuse_rrf(k):
    return lambda lists: [i for i, _ in reciprocal_rank_fusion(lists, k)]


def fuse_reserve(n, k=60):
    """Top n of each list first (interleaved), then RRF order."""
    def f(lists):
        head = []
        for r in range(n):
            for lst in lists:
                if r < len(lst) and lst[r] not in head:
                    head.append(lst[r])
        rest = [i for i, _ in reciprocal_rank_fusion(lists, k) if i not in head]
        return head + rest
    return f


VARIANTS = {
    "rrf60": fuse_rrf(60), "rrf30": fuse_rrf(30), "rrf20": fuse_rrf(20), "rrf10": fuse_rrf(10),
    "rrf5": fuse_rrf(5), "rrf15": fuse_rrf(15), "rrf12": fuse_rrf(12), "rrf8": fuse_rrf(8), "rrf1": fuse_rrf(1),
    "reserve1": fuse_reserve(1), "reserve2": fuse_reserve(2), "reserve3": fuse_reserve(3),
}


async def main():
    names = sys.argv[1:] or list(VARIANTS)
    gold = {q.id: q for q in load_gold("dev")}
    items = [s for s in searches() if s[0] in gold and gold[s[0]].evidence]
    cache = pickle.loads(CACHE.read_bytes()) if CACHE.exists() else {}
    engine = create_async_engine(settings.sqlalchemy_database_url)
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    passages_by_id = {}
    for qid, f, run, query, tickers, years, earlier in items:
        searched = tuple(sorted({*(years or []), *(earlier or [])})) or None
        key = (query, tuple(tickers or ()), searched)
        if key not in cache:
            cache[key] = await retriever.hybrid_ids(engine, openai, query, tickers, list(searched) if searched else None)
    CACHE.write_bytes(pickle.dumps(cache))
    allids = {i for sem, kw in cache.values() for i in (*sem, *kw)}
    async with engine.connect() as c:
        for p in await fetch_passages(c, list(allids)):
            passages_by_id[p.chunk_id] = p
    await engine.dispose()

    for name in names:
        fuse = VARIANTS[name]
        ranks, per_q, detail = [], {}, {}
        for qid, f, run, query, tickers, years, earlier in items:
            searched = tuple(sorted({*(years or []), *(earlier or [])})) or None
            sem, kw = cache[(query, tuple(tickers or ()), searched)]
            fused = fuse([sem, kw])
            multi = len(searched or []) > 1
            ps = [passages_by_id[i] for i in (fused if multi else fused[:SEARCH_K]) if i in passages_by_id]
            extra = retriever.EARLIER_SLOTS * len(set(earlier or []) - set(years or []))
            result = retriever.balanced(ps, years, SEARCH_K, extra) if multi else ps
            for n, ev in enumerate(gold[qid].evidence):
                if tickers and ev.ticker not in tickers:
                    continue
                rank = evidence_rank(ev, result)
                ranks.append(rank)
                detail[(qid, f, run, query, n)] = rank
                per_q.setdefault((f, run, qid, n), []).append(rank)
        found = sum(r is not None for r in ranks)
        mrr = sum(1 / r for r in ranks if r) / len(ranks)
        qfound = sum(any(r is not None for r in v) for v in per_q.values())
        print(f"{name:<9} pairs {found}/{len(ranks)}  MRR {mrr:.3f}  evidence found by any search in its run {qfound}/{len(per_q)}")
        Path(Path(__file__).parent / f"detail_{name}.json").write_text(json.dumps({"|".join(map(str, k)): v for k, v in detail.items()}))


sys.stdout.reconfigure(encoding="utf-8", errors="replace")
asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)

