# /// script
# requires-python = ">=3.12"
# ///
from __future__ import annotations

import json
from pathlib import Path
from urllib import request

# Run `uv run data/download_financebench.py`. Skips files already downloaded.
REPO = "https://raw.githubusercontent.com/patronus-ai/financebench/main"
OUTPUT_DIR = Path(__file__).resolve().parent / "financebench"
DATA_FILES = ["financebench_open_source.jsonl", "financebench_document_information.jsonl"]


def get_bytes(url: str) -> bytes:
    with request.urlopen(url, timeout=120) as response:
        return response.read()


def fetch(url: str, path: Path) -> None:
    if path.exists():
        return
    body = get_bytes(url)
    if path.suffix == ".pdf" and not body.startswith(b"%PDF-"):
        raise ValueError(f"{url} is not a PDF")
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(body)
    tmp.replace(path)


def main() -> None:
    (OUTPUT_DIR / "pdfs").mkdir(parents=True, exist_ok=True)
    for name in DATA_FILES:
        fetch(f"{REPO}/data/{name}", OUTPUT_DIR / name)

    questions = (OUTPUT_DIR / DATA_FILES[0]).read_text(encoding="utf-8").splitlines()
    doc_names = sorted({json.loads(line)["doc_name"] for line in questions})
    for i, doc_name in enumerate(doc_names, 1):
        print(f"[{i}/{len(doc_names)}] {doc_name}", flush=True)
        fetch(f"{REPO}/pdfs/{doc_name}.pdf", OUTPUT_DIR / "pdfs" / f"{doc_name}.pdf")


if __name__ == "__main__":
    main()
