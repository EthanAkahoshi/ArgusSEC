"""Replay every logged dev search: baseline vs year-aware variants."""
import asyncio
import json
import pickle
import re
import sys
from pathlib import Path

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import create_async_engine

from app.assistant.agent import SEARCH_K, covered_years
from app.filings.corpus import first_year
from app.config import settings
from app.retrieval import queries, retriever
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import YEAR, fetch_passages
from evals.gold import evidence_rank, load_gold

RUNS = ["evals/runs/dev-20261108-071244.jsonl", "evals/runs/dev-20261108-065626.jsonl", "evals/runs/dev-20261108-040050.jsonl"]
HERE = Path(__file__).parent
CACHE = HERE / "ids_cache.pkl"
KWCACHE = HERE / "kw_year_cache.pkl"


def searches():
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


def keep_year_terms(query, filtered_by_ticker=False):
    terms = queries.PERIOD_WORD.sub(" ", query)
    if filtered_by_ticker:
        terms = queries.COMPANY_NAME.sub(" ", terms)
    return " ".join(terms.split()) or query


async def main():
    gold = {q.id: q for q in load_gold("dev")}
    items = [s for s in searches() if s[0] in gold and gold[s[0]].evidence]
    cache = pickle.loads(CACHE.read_bytes()) if CACHE.exists() else {}
    kwcache = pickle.loads(KWCACHE.read_bytes()) if KWCACHE.exists() else {}
    engine = create_async_engine(settings.sqlalchemy_database_url)
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    orig_terms = queries.keyword_terms
    for qid, f, run, query, tickers, years, earlier in items:
        searched = tuple(sorted({*(years or []), *(earlier or [])})) or None
        key = (query, tuple(tickers or ()), searched)
        if key not in cache:
            cache[key] = await retriever.hybrid_ids(engine, openai, query, tickers, list(searched) if searched else None)
        if searched is None and YEAR.search(query) and key not in kwcache:
            queries.keyword_terms = keep_year_terms
            async with engine.connect() as c:
                kwcache[key] = await queries.keyword_search(c, query, retriever.CANDIDATE_K, tickers, None)
            queries.keyword_terms = orig_terms
    CACHE.write_bytes(pickle.dumps(cache))
    KWCACHE.write_bytes(pickle.dumps(kwcache))
    allids = {i for sem, kw in cache.values() for i in (*sem, *kw)} | {i for kw in kwcache.values() for i in kw}
    pid = {}
    async with engine.connect() as c:
        for p in await fetch_passages(c, list(allids)):
            pid[p.chunk_id] = p
    await engine.dispose()

    def boosted(bonus, only_unfiltered):
        def fuse(sem, kw, query, searched):
            scored = reciprocal_rank_fusion([sem, kw])
            years = set(YEAR.findall(query))
            if not years or (only_unfiltered and searched):
                return [i for i, _ in scored]
            rescored = [(i, s + bonus * any(y in pid[i].content for y in years)) for i, s in scored]
            return [i for i, _ in sorted(rescored, key=lambda p: -p[1])]
        return fuse

    def base(sem, kw, query, searched):
        return [i for i, _ in reciprocal_rank_fusion([sem, kw])]

    variants = {"base": (base, False), "kwyear": (base, True)}
    variants["kwyear+partition-u"] = (boosted(10, True), True)
    variants["partition-all"] = (boosted(10, False), False)
    for b in (0.03, 0.04, 0.06):
        variants[f"boost{b}u"] = (boosted(b, True), False)
        variants[f"boost{b}all"] = (boosted(b, False), False)
        variants[f"kwyear+boost{b}u"] = (boosted(b, True), True)

    results = {}
    for name, (fuse, kwyear) in variants.items():
        ranks, detail = [], {}
        for qid, f, run, query, tickers, years, earlier in items:
            searched = tuple(sorted({*(years or []), *(earlier or [])})) or None
            key = (query, tuple(tickers or ()), searched)
            sem, kw = cache[key]
            if kwyear and key in kwcache:
                kw = kwcache[key]
            fused = fuse(sem, kw, query, searched)
            multi = len(searched or []) > 1
            ps = [pid[i] for i in (fused if multi else fused[:SEARCH_K]) if i in pid]
            extra = retriever.EARLIER_SLOTS * len(set(earlier or []) - set(years or []))
            result = retriever.balanced(ps, years, SEARCH_K, extra) if multi else ps
            for n, ev in enumerate(gold[qid].evidence):
                if tickers and ev.ticker not in tickers:
                    continue
                rank = evidence_rank(ev, result)
                ranks.append(rank)
                detail[(qid, f[-20:], run, query, n, searched is None)] = rank
        found = sum(r is not None for r in ranks)
        mrr = sum(1 / r for r in ranks if r) / len(ranks)
        uf = [r for k, r in detail.items() if k[5]]
        print(f"{name:<22} found {found}/{len(ranks)}  MRR {mrr:.4f}   unfiltered {sum(r is not None for r in uf)}/{len(uf)}")
        results[name] = detail
    base_d = results["base"]
    for name, d in results.items():
        if name == "base":
            continue
        gained = [k for k in d if d[k] and not base_d[k]]
        lost = [k for k in d if base_d[k] and not d[k]]
        worse = sum(1 for k in d if base_d[k] and d[k] and d[k] > base_d[k]); better = sum(1 for k in d if base_d[k] and d[k] and d[k] < base_d[k])
        print(f"\n{name}: +{len(gained)} -{len(lost)}  rank better {better} worse {worse}")
        for k in gained:
            print("   +", k[0], k[3][:70], base_d[k], "->", d[k])
        for k in lost:
            print("   -", k[0], k[3][:70], base_d[k], "->", d[k])


sys.stdout.reconfigure(encoding="utf-8", errors="replace")
asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)

