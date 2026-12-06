from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.chat import router as chat_router
from app.api.documents import router as documents_router
from app.api.filings import router as filings_router
from app.api.projects import router as projects_router
from app.config import settings
from app.database import filings
from app.database.engine import create_engine, create_openai_client
from app.database.supabase import create_admin_client
from app.filings import corpus
from app.uploads.ingest import pdf_path


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.supabase = await create_admin_client()
    app.state.engine = create_engine()
    app.state.openai = create_openai_client()
    await corpus.refresh(app.state.engine)
    for document_id in await filings.fail_interrupted(app.state.engine):
        if settings.UPLOADS_DIR:
            pdf_path(document_id).unlink(missing_ok=True)
    yield
    await app.state.openai.close()
    await app.state.engine.dispose()


# No public API docs: they map every route for anyone who finds the backend.
app = FastAPI(title="Document Copilot", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(projects_router)
app.include_router(chat_router)
app.include_router(filings_router)
app.include_router(documents_router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


if __name__ == "__main__":
    # psycopg's async mode can't run on Windows' default ProactorEventLoop.
    uvicorn.run(app, loop="asyncio:SelectorEventLoop")
