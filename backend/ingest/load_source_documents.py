"""Load the Docling Markdown filings into source_documents, one row per 10-K.

Run from backend/: uv run python -m ingest.load_source_documents
Re-running updates existing rows (matched on accession_number) instead of duplicating them.
"""

import json
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import insert

from app.config import settings
from app.database.models import SourceDocument

MARKDOWN_DIR = Path(__file__).resolve().parents[2] / "data" / "markdown"


def filing_row(filing: dict[str, Any], markdown_dir: Path) -> dict[str, Any]:
    report_date = date.fromisoformat(filing["report_date"])
    # Manifest paths are written on Windows ("2024\\x.md"); normalise for any OS.
    path = markdown_dir / filing["local_path"].replace("\\", "/")
    return {
        "accession_number": filing["accession_number"],
        "ticker": filing["ticker"],
        "cik": filing["cik"],
        "form": filing["form"],
        # The fiscal year is named after the year it ends in (NVDA's FY2025 ends 2025-01-26).
        "fiscal_year": report_date.year,
        "filing_date": date.fromisoformat(filing["filing_date"]),
        "report_date": report_date,
        "source_url": filing["source_url"],
        "markdown": path.read_text(encoding="utf-8"),
    }


def main() -> None:
    manifest = json.loads((MARKDOWN_DIR / "manifest.json").read_text(encoding="utf-8"))
    rows = [filing_row(filing, MARKDOWN_DIR) for filing in manifest["filings"]]

    statement = insert(SourceDocument).values(rows)
    statement = statement.on_conflict_do_update(
        index_elements=["accession_number"],
        set_={key: statement.excluded[key] for key in rows[0] if key != "accession_number"},
    )
    # psycopg 3 driver, same as Alembic; the default postgresql:// would look for psycopg2.
    engine = create_engine(settings.DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1))
    with engine.begin() as connection:
        connection.execute(statement)

    for row in rows:
        print(f"{row['ticker']} FY{row['fiscal_year']}  {row['accession_number']}  {len(row['markdown']):,} chars")
    print(f"Loaded {len(rows)} filings into source_documents.")


if __name__ == "__main__":
    main()
