# Scratch analysis scripts

One-off diagnostic scripts used during the eval work on 2026-11-07/08, kept so a later session can reuse them. They are not part of the app or the test suite, and some hardcode run-file names. Run from `backend\` with `$env:PYTHONPATH='.'`.

- `find.py TICKER 'phrase' ...`: hit counts per fiscal year, with context, for phrases in the chunk files. Used to write and check answer keys.
- `replay.py [variant ...]`: replays every agent search logged in dev run files under fusion variants and reports expected passages found in the top 8 and MRR. Caches results in `ids_cache.pkl` next to itself. This is the starting point for the BM25 replay; update `RUNS` and the variants.
- `replay_year.py`: the same replay, used to test keeping years in keyword terms.
- `replay_bm25.py [max_searches]`: replays the five 2026-11-08 dev runs with today's keyword ranking against BM25 variants A (phrase/all-words tiers, then BM25) and B (BM25 only); reports found, MRR, run-level, keyword-search ms and every lost pair. Caches embeddings in `bm25_embeddings.pkl` (don't commit it).
- `slots.py`: replays logged searches at different `SEARCH_K` values.
- `explain_rank.py`: shows each passage's semantic and keyword rank and fused score for one search.
- `round_misses.py RUN_NAME`: prints every missed run in a run file, with its searches, answer and citations.
- `test2_key_verification.md`: the independent check of the 46 test2 answer keys before the held-out run.
