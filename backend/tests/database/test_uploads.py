import asyncio
import uuid
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest
from sqlalchemy.dialects import postgresql

from app.database.filings import MAX_ACTIVE
from app.database.uploads import (
    DAILY_UPLOADS_PER_USER,
    MAX_UPLOADS_PER_USER,
    create_upload,
    file_title,
    upload_refusal,
)

FREE = {"active": 0, "today": 0, "kept": 0}


def refused(**changes):
    result = upload_refusal(**{**FREE, **changes})
    return result and (result.status_code, str(result))


def test_an_upload_with_room_is_accepted():
    assert refused() is None
    assert refused(active=MAX_ACTIVE - 1, today=DAILY_UPLOADS_PER_USER - 1, kept=MAX_UPLOADS_PER_USER - 1) is None


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"active": MAX_ACTIVE}, (429, "Several documents are being added already. Try again in a few minutes.")),
        ({"today": DAILY_UPLOADS_PER_USER}, (429, "You can upload 10 PDFs a day. Try again tomorrow.")),
        ({"kept": MAX_UPLOADS_PER_USER}, (429, "You can keep 50 uploaded PDFs. Remove one to upload another.")),
    ],
)
def test_full_queue_daily_cap_and_total_cap_are_refused(changes, expected):
    assert refused(**changes) == expected


class Recorder:
    """An engine whose connection records each statement; counts come back as `counts`."""

    def __init__(self, counts=(0, 0, 0, 0)) -> None:
        self.statements = []
        self.counts = counts

    @asynccontextmanager
    async def begin(self):
        yield self

    connect = begin

    async def execute(self, statement):
        compiled = statement.compile(dialect=postgresql.dialect())
        self.statements.append((str(compiled), list(compiled.params.values())))
        return SimpleNamespace(one=lambda: self.counts)

    async def scalar(self, statement):
        await self.execute(statement)
        return uuid.uuid4()


def test_caps_count_only_my_uploads_and_a_queued_upload_gets_a_fresh_document_id():
    engine, bob = Recorder(), uuid.uuid4()
    request_id, document_id = asyncio.run(create_upload(engine, bob, "bob@example.com", "Lease"))
    assert isinstance(request_id, uuid.UUID) and isinstance(document_id, uuid.UUID)
    [(counts, params)] = [s for s in engine.statements if "count(*)" in s[0]]
    assert "filing_requests.requested_by = %(requested_by_1)s::UUID AND filing_requests.kind = %(kind_1)s" in counts
    assert "source_documents.owner_id = %(owner_id_1)s::UUID AND source_documents.kind = %(kind_2)s" in counts
    assert params.count(bob) >= 2
    [(_, values)] = [s for s in engine.statements if "INSERT INTO filing_requests" in s[0]]
    assert "upload" in values and document_id in values and "Lease" in values


def test_pending_uploads_count_toward_the_total():
    engine = Recorder(counts=(0, 0, MAX_UPLOADS_PER_USER - 1, 1))
    with pytest.raises(Exception, match="keep 50"):
        asyncio.run(create_upload(engine, uuid.uuid4(), "bob@example.com", "Lease"))
    assert not [s for s in engine.statements if "INSERT" in s[0]]


def test_a_file_is_found_only_for_its_owner():
    class Engine(Recorder):
        async def scalar(self, statement):
            await self.execute(statement)

    engine, alice = Engine(), uuid.uuid4()
    asyncio.run(file_title(engine, uuid.uuid4(), alice))
    [(sql, params)] = engine.statements
    assert "source_documents.kind = %(kind_1)s" in sql and "upload" in params
    assert "source_documents.owner_id IS NULL OR source_documents.owner_id = %(owner_id_1)s" in sql and alice in params
