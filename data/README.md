# Data

Local data artifacts for development live here.

- `downloads/` holds raw source files fetched from SEC EDGAR, grouped by year.
- Downloaded payloads are gitignored because the corpus can get large.
- Fetch a sample corpus with `uv run data/download.py` 
- Convert it to Markdown with `uv run data/to_markdown.py` (Docling). Output goes to `markdown/`, mirroring the year folders, with its own `manifest.json` pointing at the `.md` files. Also gitignored.
- Chunk it with `uv run data/chunk_markdown.py` (Docling HybridChunker, 512 cl100k_base tokens). Output goes to `chunks/<year>/*.jsonl`, one chunk per line, plus `manifest.json`. Also gitignored; `backend/ingest/` embeds and loads these.
