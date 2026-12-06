# /// script
# requires-python = ">=3.12"
# dependencies = ["docling"]
#
# [tool.uv]
# exclude-newer = "7 days"
# ///
from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path


# Run `uv run data/to_markdown.py` after `uv run data/download.py`.
# `uv run data/to_markdown.py --self-check` tests the cleanup without running Docling.
DATA_DIR = Path(__file__).resolve().parent
INPUT_DIR = DATA_DIR / "downloads"
OUTPUT_DIR = DATA_DIR / "markdown"

# The cleanup lives in the backend so the app runs the same code when a user adds a filing.
sys.path.insert(0, str(DATA_DIR.parent / "backend"))
from app.filings.markdown import clean_markdown  # noqa: E402


def _self_check() -> None:
    raw = "\n".join([
        "See [Item 7](#i7) &amp; [SEC](https://sec.gov). Item 6. [[Reserved]](#i6)",
        "",
        "|          |          |      |      |   |      |      |",
        "|----------|----------|------|------|---|------|------|",
        "|          |          | 2021 | 2021 |   | 2020 | 2020 |",
        "| Revenue  | Revenue  | $    | 100  |   | $    | 90   |",
        "| Treasury | Treasury | ( 5  | )    |   | ( 5  | )    |",
        "| Growth   | Growth   | 4    | %    |   | -    | %    |",
        "| R&amp;D  | R&amp;D  | 3    | 3    |   | 2    | 2    |",
        "| A &#124; B | A &#124; B | 1 | 1 |   | 1    | 1    |",
        "|          |          |      |      |   |      |      |",
        "",
        "| | |",
        "|---|---|",
        "| | |",
        "",
        "Item 1A. Risk Factors",
        "ITEM 1A. RIS K FACTORS",
        "| Item 7. | Management's Discussion |",
        "",
        "| Item 1. | Business | 3 |",
        "| Item 2. | Properties | 18 |",
        "",
        "Item 1",
        "See Item 7 of Part II.",
        "# In accordance with Item 601(b)(32)(ii)",
        "",
        "| (In millions) |      |      |",
        "|---------------|------|------|",
        "| Year Ended    | 2025 | 2024 |",
        "| Revenue       | 10   | 9    |",
        "",
        "| Gross margin: |       |       |",
        "|---------------|-------|-------|",
        "| Products      | 35.3% | 31.5% |",
        "",
        "|        | Year Ended December 31, | Year Ended December 31, |",
        "|--------|-------------------------|-------------------------|",
        "|        | 2023                    | 2024                    |",
        "| Income | $14,877                 | $24,967                 |",
        "",
        "|        | Year Ended | Year Ended |          |",
        "|--------|------------|------------|----------|",
        "|        | 2023       | 2024       | % Change |",
        "| Income | 10         | 12         | 20%      |",
        "",
        "| (In millions) | (In millions) | (In millions) |",
        "|---------------|---------------|---------------|",
        "| June 30,      | 2021          | 2020          |",
        "| Revenue       | 10            | 9             |",
        "",
        "|            | Maturity | Rate  | 2024  |",
        "|------------|----------|-------|-------|",
        "| 2012 Notes | 2022     | 2.50% | 1,250 |",
        "",
        "|        | Years ended          | Years ended          |",
        "|--------|----------------------|----------------------|",
        "|        | September 25,   2021 | September 26,   2020 |",
        "| Income | 10                   | 9                    |",
        "",
        "| Signature | Title | Date             |",
        "|-----------|-------|------------------|",
        "| /s/ Pat   | CEO   | February 1, 2022 |",
    ])
    expected = "\n".join([
        "See Item 7 & [SEC](https://sec.gov). Item 6. [Reserved]",
        "",
        "|  | 2021 | 2020 |",
        "|---|---|---|",
        "| Revenue | $100 | $90 |",
        "| Treasury | (5) | (5) |",
        "| Growth | 4% | —% |",
        "| R&D | 3 | 2 |",
        "| A \\| B | 1 | 1 |",
        "",
        "",
        "## Item 1A. Risk Factors",
        "## Item 1A. Risk Factors",
        "## Item 7. Management's Discussion and Analysis of Financial Condition and Results of"
        " Operations",
        "",
        "| Item 1. | Business | 3 |",
        "|---|---|---|",
        "| Item 2. | Properties | 18 |",
        "",
        "Item 1",
        "See Item 7 of Part II.",
        "\\# In accordance with Item 601(b)(32)(ii)",
        "",
        "| (In millions) Year Ended | 2025 | 2024 |",
        "|---|---|---|",
        "| Revenue | 10 | 9 |",
        "",
        "| Gross margin: |  |  |",
        "|---|---|---|",
        "| Products | 35.3% | 31.5% |",
        "",
        "|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |",
        "|---|---|---|",
        "| Income | $14,877 | $24,967 |",
        "",
        "|  | Year Ended 2023 | Year Ended 2024 | % Change |",
        "|---|---|---|---|",
        "| Income | 10 | 12 | 20% |",
        "",
        "| (In millions) June 30, | (In millions) 2021 | (In millions) 2020 |",
        "|---|---|---|",
        "| Revenue | 10 | 9 |",
        "",
        "|  | Maturity | Rate | 2024 |",
        "|---|---|---|---|",
        "| 2012 Notes | 2022 | 2.50% | 1,250 |",
        "",
        "|  | Years ended September 25,   2021 | Years ended September 26,   2020 |",
        "|---|---|---|",
        "| Income | 10 | 9 |",
        "",
        "| Signature | Title | Date |",
        "|---|---|---|",
        "| /s/ Pat | CEO | February 1, 2022 |",
    ]) + "\n"
    assert clean_markdown(raw) == expected, clean_markdown(raw)
    print("self-check passed")


def convert_filings() -> tuple[dict, list[str]]:
    from docling.document_converter import DocumentConverter  # heavy; not needed for --self-check

    source = json.loads((INPUT_DIR / "manifest.json").read_text(encoding="utf-8"))
    manifest = {k: v for k, v in source.items() if k not in ("filings", "downloaded_count")}
    manifest.update(
        generated_at_utc=datetime.now(UTC).isoformat(), converted_count=0, filings=[]
    )
    failures = []
    converter = DocumentConverter()

    for filing in source["filings"]:
        # Same relative path as the download, in the manifest's own separator style.
        md_path = os.path.splitext(filing["local_path"])[0] + ".md"
        print(f"Converting {filing['local_path']}", flush=True)
        try:
            result = converter.convert(INPUT_DIR / filing["local_path"])
        except Exception as error:  # one bad filing shouldn't lose the rest of the batch
            failures.append(f"{filing['local_path']}: {error}")
            continue

        output_path = OUTPUT_DIR / md_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(clean_markdown(result.document.export_to_markdown()), encoding="utf-8")
        manifest["filings"].append({**filing, "local_path": md_path})
        manifest["converted_count"] += 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = OUTPUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest, failures


if __name__ == "__main__":
    if "--self-check" in sys.argv:
        _self_check()
        sys.exit(0)
    manifest, failures = convert_filings()
    print(f"Converted {manifest['converted_count']} filing(s) into {OUTPUT_DIR}")
    print(f"Manifest: {OUTPUT_DIR / 'manifest.json'}")
    for failure in failures:
        print(f"FAILED {failure}", file=sys.stderr)
    sys.exit(1 if failures else 0)
