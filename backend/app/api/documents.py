"""Uploaded PDFs: upload one, and read back its original. Listing and deleting go through /filings."""

import re
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import FileResponse

# Starlette's, not FastAPI's subclass: request.form() returns these.
from starlette.datastructures import UploadFile

from app.api.chat import Engine, OpenAIClient, User
from app.config import settings
from app.database import uploads
from app.database.filings import Refused
from app.uploads import ingest

router = APIRouter()

MAX_BYTES = 20 * 1024 * 1024
# Room for the multipart boundaries and headers around the file.
MULTIPART_SLACK = 64 * 1024
MAGIC = b"%PDF-"
MAX_TITLE_CHARS = 120
READ_CHUNK = 1024 * 1024
TOO_BIG = f"PDFs can be up to {MAX_BYTES // (1024 * 1024)} MB."


def title_of(filename: str | None) -> str:
    """A display title from the browser's file name: no folders, no .pdf, one line, printable only."""
    name = re.split(r"[\\/]", filename or "")[-1]
    name = re.sub(r"\.pdf$", "", name, flags=re.IGNORECASE)
    # Whitespace such as tabs and newlines becomes a space; other unprintable characters, such
    # as bidi overrides, are dropped.
    printable = "".join(" " if char.isspace() else char for char in name if char.isprintable() or char.isspace())
    title = " ".join(printable.split())
    return title[:MAX_TITLE_CHARS].strip() or "Untitled PDF"


async def save_pdf(file: UploadFile, path: Path) -> None:
    """Copy the upload to path, refusing a file that's too big or doesn't start like a PDF."""
    size = 0
    with path.open("wb") as out:
        while chunk := await file.read(READ_CHUNK):
            if size == 0 and not chunk.startswith(MAGIC):
                raise Refused(415, "That file isn't a PDF.")
            size += len(chunk)
            if size > MAX_BYTES:
                raise Refused(413, TOO_BIG)
            out.write(chunk)
    if size == 0:
        raise Refused(415, "That file isn't a PDF.")


@router.post("/documents/upload", status_code=202)
async def upload(
    request: Request, user: User, engine: Engine, openai: OpenAIClient, background: BackgroundTasks
) -> dict[str, Any]:
    """multipart/form-data with one `file` part. Read here rather than as an UploadFile parameter,
    so a signed-out or oversized request is refused before the body is parsed."""
    if settings.UPLOADS_DIR is None:
        raise HTTPException(503, "Uploads aren't turned on for this server.")
    length = request.headers.get("content-length", "")
    if length.isdigit() and int(length) > MAX_BYTES + MULTIPART_SLACK:
        raise HTTPException(413, TOO_BIG)
    # shortcut: a chunked body without Content-Length is parsed before the size check (Starlette
    # spools it to disk); Caddy's request_body max_size caps it at 25 MB. Stream-parse if that matters.
    partial = settings.UPLOADS_DIR / f".{uuid.uuid4()}.part"
    try:
        async with request.form(max_files=1, max_fields=0) as form:
            file = form.get("file")
            if not isinstance(file, UploadFile):
                raise HTTPException(422, "Send the PDF as the form field `file`.")
            await save_pdf(file, partial)
            title = title_of(file.filename)
        request_id, document_id = await uploads.create_upload(engine, user.id, user.email, title)
        partial.rename(ingest.pdf_path(document_id))
    except Refused as refused:
        raise HTTPException(refused.status_code, str(refused)) from refused
    finally:
        partial.unlink(missing_ok=True)
    background.add_task(ingest.run_upload, engine, openai, request_id, document_id, title, user.id)
    return {"id": request_id, "title": title, "status": "queued"}


@router.get("/documents/{document_id}/file")
async def download(document_id: uuid.UUID, user: User, engine: Engine) -> FileResponse:
    # Same 404 for missing, a 10-K and another user's upload, so ids can't be probed.
    title = await uploads.file_title(engine, document_id, user.id)
    path = ingest.pdf_path(document_id) if settings.UPLOADS_DIR else None
    if title is None or path is None or not path.is_file():
        raise HTTPException(404, "Document not found")
    # Starlette quotes the name, switching to filename*= for anything outside plain ASCII.
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"{title}.pdf",
        content_disposition_type="inline",
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )
