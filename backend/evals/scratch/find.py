"""Usage: find.py TICKER PHRASE [PHRASE...]  -> hits by fiscal year with a context snippet."""

import sys

from evals.check_gold import load_chunks
from evals.gold import cleaned, contains

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ticker, phrases = sys.argv[1].upper(), sys.argv[2:]
chunks = [c for c in load_chunks() if c[0] == ticker]
for phrase in phrases:
    hits = [(y, p, t) for _, y, t, p in chunks if contains(t, phrase)]
    print(f"== {ticker} '{phrase}': {len(hits)} hits, years {sorted({h[0] for h in hits})}")
    for year, page, text in hits[:3]:
        flat = cleaned(text)
        i = flat.find(cleaned(phrase))
        print(f"   FY{year} p.{page}: ...{flat[max(0, i - 220):i + 120]}...")
