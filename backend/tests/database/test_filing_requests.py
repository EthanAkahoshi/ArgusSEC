import asyncio
import uuid
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest
from sqlalchemy.dialects import postgresql

from app.database.filings import (
    DAILY_LIMIT_PER_USER,
    MAX_ACTIVE,
    create_request,
    has_accession,
    refusal,
)

FREE = {"stored": False, "being_added": False, "active": 0, "today": 0}


def refused(**changes):
    result = refusal("TSLA", 2023, **{**FREE, **changes})
    return result and (result.status_code, str(result))


def test_a_new_filing_with_room_is_accepted():
    assert refused() is None
    assert refused(active=MAX_ACTIVE - 1, today=DAILY_LIMIT_PER_USER - 1) is None


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"stored": True}, (409, "TSLA FY2023 is already in the filings.")),
        ({"being_added": True}, (409, "TSLA FY2023 is already being added.")),
        ({"active": MAX_ACTIVE}, (429, "Several filings are being added already. Try again in a few minutes.")),
        ({"today": DAILY_LIMIT_PER_USER}, (429, "You can add 5 filings a day. Try again tomorrow.")),
    ],
)
def test_duplicates_and_caps_are_refused(changes, expected):
    assert refused(**changes) == expected


def test_a_duplicate_is_reported_before_a_full_queue():
    assert refused(stored=True, active=MAX_ACTIVE, today=DAILY_LIMIT_PER_USER)[0] == 409


class Recorder:
    """An engine whose connection records each statement and finds nothing stored or queued."""

    def __init__(self) -> None:
        self.statements = []

    @asynccontextmanager
    async def begin(self):
        yield self

    connect = begin

    async def execute(self, statement):
        compiled = statement.compile(dialect=postgresql.dialect())
        self.statements.append((str(compiled), list(compiled.params.values())))
        return SimpleNamespace(one=lambda: (False, False, 0, 0))

    async def scalar(self, statement):
        await self.execute(statement)
        return uuid.uuid4()


def test_duplicate_check_sees_shared_and_own_filings_and_only_my_queued_requests():
    engine, bob = Recorder(), uuid.uuid4()
    asyncio.run(create_request(engine, bob, "bob@example.com", "TSLA", 2023))
    [(checks, params)] = [s for s in engine.statements if "EXISTS" in s[0]]
    # Another user's private copy or queued request is neither a duplicate nor revealed.
    assert "source_documents.owner_id IS NULL OR source_documents.owner_id = " in checks
    assert "filing_requests.requested_by = %(requested_by_1)s" in checks
    assert params.count(bob) >= 2


def test_has_accession_ignores_other_users_copies():
    engine, bob = Recorder(), uuid.uuid4()
    asyncio.run(has_accession(engine, "0001-24-000001", bob))
    [(sql, params)] = engine.statements
    assert "source_documents.owner_id IS NULL OR source_documents.owner_id = " in sql and bob in params
