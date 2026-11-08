import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
name = sys.argv[1]
rows = [json.loads(l) for l in open(f"evals/runs/{name}.jsonl", encoding="utf-8").read().splitlines()[1:]]
for r in rows:
    if not r["correct"]:
        print(f"\n-- {r['question_id']} run {r['run']} {r['status']} refused={r['refused']} tokens={r['input_tokens']:,}")
        print("   searches:", [(s.get("ticker"), s.get("fiscal_years"), s["query"][:60]) for s in r.get("searches", [])])
        print("  ", (r.get("answer") or "")[:400].replace("\n", " "))
        for c in r.get("citations") or []:
            print(f"   [{c['number']}] {c['ticker']} FY{c['fiscal_year']}: {c['quote'][:120]}")
