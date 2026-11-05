from fastapi import Request
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.config import settings

# Each search holds 2 connections, so one run at MAX_SEARCHES parallel searches needs 24.
POOL_SIZE = 10
MAX_OVERFLOW = 14
# Waits out per-minute rate limits; multi-company questions can hit them.
OPENAI_MAX_RETRIES = 8


def create_engine() -> AsyncEngine:
    return create_async_engine(
        settings.sqlalchemy_database_url,
        pool_size=POOL_SIZE,
        max_overflow=MAX_OVERFLOW,
        pool_pre_ping=True,
    )


def create_openai_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=OPENAI_MAX_RETRIES
    )


def get_engine(request: Request) -> AsyncEngine:
    return request.app.state.engine


def get_openai(request: Request) -> AsyncOpenAI:
    return request.app.state.openai
