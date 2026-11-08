"""Dev only. Replay the agent's real searches from the locked dev run at several k. Embedding cost only.

Neighbor years are switched off, so this measures the slot count alone.
For each run: is each expected passage in the results of at least one of its searches?
"""

import asyncio
import json
import sys
from statistics import mean

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings
from app.retrieval import retriever
from evals.gold import evidence_rank, load_gold

KS = (6, 8, 10, 12)
retriever.widened = lambda years: years
gold = {q.id: q for q in load_gold("dev")}


async def main():
    rows = [json.loads(l) for l in open("evals/runs/dev-20261108-004931.jsonl", encoding="utf-8").read().splitlines()[1:]]
    rows = [r for r in rows if gold[r["question_id"]].evidence and r.get("searches")]
    engine = create_async_engine(settings.sqlalchemy_database_url)
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    found = {k: 0 for k in KS}
    chars = {k: [] for k in KS}
    total = 0
    edge = []
    try:
        for r in rows:
            q = gold[r["question_id"]]
            best = {k: {i: None for i in range(len(q.evidence))} for k in KS}
            for s in r["searches"]:
                tickers = [s["ticker"]] if s.get("ticker") else None
                for k in KS:
                    passages = await retriever.search(engine, openai, s["query"], tickers, s.get("fiscal_years"), k=k)
                    chars[k].append(sum(len(p.content) for p in passages))
                    for i, ev in enumerate(q.evidence):
                        rank = evidence_rank(ev, passages)
                        if rank and (best[k][i] is None or rank < best[k][i]):
                            best[k][i] = rank
            for i in range(len(q.evidence)):
                total += 1
                for k in KS:
                    found[k] += best[k][i] is not None
                if best[6][i] in (5, 6):
                    edge.append(q.id)
        for k in KS:
            print(f"k={k:<3} expected passages found {found[k]}/{total} ({found[k] / total:.0%})   "
                  f"~{mean(chars[k]) / 4:,.0f} tokens of passages per search")
        print(f"\nat k=6, found only in slot 5 or 6 (fragile): {len(edge)} -> {sorted(set(edge))}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
