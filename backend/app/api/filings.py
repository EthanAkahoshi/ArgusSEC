import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, Response
from pydantic import AliasChoices, BaseModel, Field, StringConstraints, field_validator

from app.api.chat import Engine, OpenAIClient, User
from app.config import settings
from app.database import filings, uploads
from app.filings import corpus, ingest
from app.retrieval import queries
from app.uploads.ingest import pdf_path

router = APIRouter()

# EDGAR tickers are letters plus a class suffix (BRK.B); anything else never reaches EDGAR.
# The pattern runs before to_upper, so it takes either case.
Ticker = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z.]{1,6}$")
]
# EDGAR's full-text era starts in 2001; earlier 10-Ks are plain text the converter can't read well.
FIRST_FISCAL_YEAR = 2001


class NewFiling(BaseModel):
    ticker: Ticker
    fiscal_year: int = Field(validation_alias=AliasChoices("fiscalYear", "fiscal_year"))

    @field_validator("fiscal_year")
    @classmethod
    def plausible_year(cls, year: int) -> int:
        # A fiscal year can end late in the calendar year, so its 10-K may not exist until next year.
        if not FIRST_FISCAL_YEAR <= year <= datetime.now(UTC).year:
            raise ValueError(f"must be between {FIRST_FISCAL_YEAR} and this year")
        return year


def covered(years: corpus.Years) -> list[dict[str, Any]]:
    return [
        {"ticker": ticker, "company": corpus.COMPANY_NAMES.get(ticker, ticker), "fiscal_years": years[ticker]}
        for ticker in corpus.tickers(years)
    ]


@router.get("/filings")
async def list_filings(user: User, engine: Engine) -> dict[str, Any]:
    """companies: what this user's answers cover. shared: the corpus everyone has.
    documents: the filings this user added, which only they can see. uploads: their PDFs.
    The requests lists say how recent additions went."""
    own = await filings.own_documents(engine, user.id)
    years = corpus.merged([(document["ticker"], document["fiscal_year"]) for document in own])
    return {
        "companies": covered(years),
        "shared": covered(corpus.YEARS),
        "documents": own,
        "requests": await filings.recent_requests(engine, user.id),
        "uploads": await uploads.own_uploads(engine, user.id),
        "upload_requests": await uploads.recent_uploads(engine, user.id),
    }


@router.post("/filings", status_code=202)
async def add_filing(
    body: NewFiling, user: User, engine: Engine, openai: OpenAIClient, background: BackgroundTasks
) -> dict[str, Any]:
    if not settings.SEC_USER_AGENT:
        raise HTTPException(503, "Adding 10-Ks by ticker is turned off. Upload a PDF instead.")
    try:
        request_id = await filings.create_request(engine, user.id, user.email, body.ticker, body.fiscal_year)
    except filings.Refused as refused:
        raise HTTPException(refused.status_code, str(refused)) from refused
    background.add_task(
        ingest.run_request, engine, openai, request_id, body.ticker, body.fiscal_year, user.id
    )
    return {"id": request_id, "ticker": body.ticker, "fiscal_year": body.fiscal_year, "status": "queued"}


@router.delete("/filings/documents/{document_id}", status_code=204)
async def delete_document(document_id: uuid.UUID, user: User, engine: Engine) -> Response:
    # The owner filter in the delete is the guard: shared, missing and not-yours are all 404.
    if not await filings.delete_document(engine, document_id, user.id):
        raise HTTPException(404, "Filing not found")
    # Only uploads have a stored PDF; for a 10-K there's no such file.
    if settings.UPLOADS_DIR:
        pdf_path(document_id).unlink(missing_ok=True)
    queries.forget_corpus_stats()
    return Response(status_code=204)
