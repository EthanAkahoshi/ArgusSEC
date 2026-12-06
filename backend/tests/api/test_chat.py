import asyncio
import json
import uuid
from datetime import date

import pytest
from fastapi.testclient import TestClient
from pydantic_ai.messages import FunctionToolCallEvent, ToolCallPart

from app.assistant.agent import FAILURE_MESSAGES, AnswerFailed
from app.assistant.outputs import Citation, GroundedAnswer
from app.auth.dependencies import CurrentUser, get_current_user
from app.chat import orchestrator
from app.chat.messages import UIMessage
from app.database import chats
from app.database.engine import get_engine, get_openai
from app.database.supabase import get_db
from app.main import app
from app.retrieval.queries import SourcePassage

ALICE = CurrentUser(id=uuid.uuid4(), email="alice@example.com")
BOB_ID = uuid.uuid4()
THREAD_ID = uuid.uuid4()


@pytest.fixture
def client(monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: ALICE
    app.dependency_overrides[get_db] = lambda: None
    app.dependency_overrides[get_engine] = lambda: None
    app.dependency_overrides[get_openai] = lambda: None
    monkeypatch.setattr(orchestrator, "STREAM_DELAY_SECONDS", 0)
    yield TestClient(app)
    app.dependency_overrides.clear()


def use_thread(monkeypatch, owner_id, title=None):
    async def get_thread(db, thread_id):
        return {"id": str(thread_id), "user_id": str(owner_id), "title": title}

    monkeypatch.setattr(chats, "get_thread", get_thread)


def stream_body(text="What was Apple's revenue?", role="user"):
    message = {"id": "m1", "role": role, "parts": [{"type": "text", "text": text}]}
    return {"threadId": str(THREAD_ID), "messages": [message]}


def parse_stream(text):
    events = [event.removeprefix("data: ") for event in text.split("\n\n") if event]
    assert events[-1] == "[DONE]"
    return [json.loads(event) for event in events[:-1]]


def grounded(answer="  Revenue was $10 [1].", insufficient_evidence=False) -> GroundedAnswer:
    passage = SourcePassage(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        chunk_index=1,
        ticker="GOOGL",
        fiscal_year=2024,
        form="10-K",
        filing_date=date(2025, 2, 4),
        section="Item 7.",
        page=None,
        source_url="https://www.sec.gov/x.htm",
        content="Revenue was $10 in the year.",
    )
    citation = Citation(number=1, chunk_id=str(passage.chunk_id), quote="Revenue was $10 in the year.")
    return GroundedAnswer(
        answer=answer,
        citations=[citation],
        insufficient_evidence=insufficient_evidence,
        cited_passages=[passage],
    )


def use_answer(monkeypatch, outcome):
    asked = []

    async def fake_answer(engine, openai, question, usage=None, event_stream_handler=None, user_id=None):
        asked.append(user_id)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(orchestrator, "answer", fake_answer)
    return asked


def record_saves(monkeypatch, log=None):
    saved = []

    async def save_turn(engine, thread, user_message, assistant_message, result):
        saved.append((user_message, assistant_message, result))
        if log is not None:
            log.append("saved")

    monkeypatch.setattr(chats, "save_turn", save_turn)
    return saved


def test_stream_validates_saves_then_sends_citations_and_text(client, monkeypatch):
    use_thread(monkeypatch, ALICE.id)
    result = grounded()
    asked = use_answer(monkeypatch, result)
    saved = record_saves(monkeypatch)

    response = client.post("/chat/stream", json=stream_body())

    assert response.status_code == 200
    # The run searches only what this user may see.
    assert asked == [ALICE.id]
    assert response.headers["x-vercel-ai-ui-message-stream"] == "v1"
    chunks = parse_stream(response.text)
    assert [c["type"] for c in chunks[:3]] == ["start", "data-citations", "text-start"]
    assert [c["type"] for c in chunks[-2:]] == ["text-end", "finish"]
    reply = "".join(c["delta"] for c in chunks if c["type"] == "text-delta")
    assert reply == "Revenue was $10 [1]."

    [(user_message, assistant_message, _)] = saved
    assert user_message.keys() == assistant_message.keys()
    assert user_message["role"] == "user"
    assert user_message["content"] == "What was Apple's revenue?"
    assert user_message["parts"] == [{"type": "text", "text": "What was Apple's revenue?"}]
    assert assistant_message["role"] == "assistant"
    assert assistant_message["content"] == reply
    assert str(assistant_message["id"]) == chunks[0]["messageId"]
    assert user_message["created_at"] < assistant_message["created_at"]


def test_citations_carry_what_the_source_panel_needs(client, monkeypatch):
    use_thread(monkeypatch, ALICE.id)
    use_answer(monkeypatch, grounded(insufficient_evidence=True))
    saved = record_saves(monkeypatch)

    chunks = parse_stream(client.post("/chat/stream", json=stream_body()).text)

    [part] = [c for c in chunks if c["type"] == "data-citations"]
    assert part["data"]["insufficient_evidence"] is True
    [citation] = part["data"]["citations"]
    assert citation["number"] == 1
    source = citation["source"]
    assert source["company"] == "Alphabet"
    assert source["location"] == "Item 7."
    assert source["page"] is None
    assert source["filing_date"] == "2025-02-04"
    assert source["content"] == "Revenue was $10 in the year."
    assert saved[0][1]["parts"][0] == part
    assert saved[0][1]["parts"][1] == {"type": "text", "text": "Revenue was $10 [1]."}


@pytest.mark.parametrize("reason", ["grounding", "limit", "upstream"])
def test_failed_answer_sends_one_error_and_saves_nothing(client, monkeypatch, reason):
    use_thread(monkeypatch, ALICE.id)
    use_answer(monkeypatch, AnswerFailed(reason))
    saved = record_saves(monkeypatch)

    chunks = parse_stream(client.post("/chat/stream", json=stream_body()).text)

    assert [c["type"] for c in chunks] == ["start", "data-failure", "error"]
    assert chunks[1]["data"] == {"reason": reason}
    assert chunks[2]["errorText"] == FAILURE_MESSAGES[reason]
    assert saved == []


def test_statuses_stream_first_and_save_with_the_answer(client, monkeypatch):
    use_thread(monkeypatch, ALICE.id)
    saved = record_saves(monkeypatch)
    call = FunctionToolCallEvent(
        ToolCallPart("search_filings", {"query": "x", "ticker": "AAPL"}, "a"), args_valid=True
    )

    async def fake_answer(engine, openai, question, usage=None, event_stream_handler=None, user_id=None):
        async def events():
            yield call

        await event_stream_handler(None, events())
        return grounded()

    monkeypatch.setattr(orchestrator, "answer", fake_answer)

    chunks = parse_stream(client.post("/chat/stream", json=stream_body()).text)

    assert [c["type"] for c in chunks[:4]] == [
        "start",
        "data-status",
        "data-status",
        "data-citations",
    ]
    assert chunks[1]["data"] == {"label": "Searching Apple filings", "state": "active"}
    assert chunks[2]["data"] == {"label": "Searching Apple filings", "state": "done"}
    assert saved[0][1]["parts"][1] == chunks[2]


def test_disconnect_cancels_the_run_and_saves_nothing(monkeypatch):
    monkeypatch.setattr(orchestrator, "DISCONNECT_POLL_SECONDS", 0.01)
    saved = record_saves(monkeypatch)
    cancelled = []

    async def fake_answer(engine, openai, question, usage=None, event_stream_handler=None, user_id=None):
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.append(True)
            raise

    monkeypatch.setattr(orchestrator, "answer", fake_answer)

    async def gone():
        return True

    async def run_turn():
        question = UIMessage(id="m1", role="user", parts=[{"type": "text", "text": "Hi"}])
        thread = {"id": str(THREAD_ID), "user_id": str(ALICE.id), "title": None}
        turn = orchestrator.stream_turn(None, None, thread, question, gone, ALICE.id)
        chunks = [chunk async for chunk in turn]
        await asyncio.sleep(0)
        return chunks

    chunks = asyncio.run(run_turn())

    assert len(chunks) == 1
    assert cancelled == [True]
    assert saved == []


def test_unexpected_failure_leaks_no_detail(client, monkeypatch):
    use_thread(monkeypatch, ALICE.id)
    use_answer(monkeypatch, RuntimeError("postgres://secret-host down"))
    record_saves(monkeypatch)

    chunks = parse_stream(client.post("/chat/stream", json=stream_body()).text)

    assert chunks[-1] == {"type": "error", "errorText": orchestrator.UNEXPECTED_FAILURE}


def test_failed_save_shows_no_answer_text(client, monkeypatch):
    use_thread(monkeypatch, ALICE.id)
    use_answer(monkeypatch, grounded())

    async def save_turn(*args):
        raise RuntimeError("insert failed")

    monkeypatch.setattr(chats, "save_turn", save_turn)

    chunks = parse_stream(client.post("/chat/stream", json=stream_body()).text)

    assert [c["type"] for c in chunks] == ["start", "error"]


def test_other_users_thread_is_404(client, monkeypatch):
    use_thread(monkeypatch, BOB_ID)

    async def must_not_run(*args):
        raise AssertionError("touched another user's thread")

    monkeypatch.setattr(chats, "list_messages", must_not_run)
    monkeypatch.setattr(chats, "save_turn", must_not_run)

    assert client.get(f"/threads/{THREAD_ID}/messages").status_code == 404
    assert client.post("/chat/stream", json=stream_body()).status_code == 404


def test_missing_thread_is_404(client, monkeypatch):
    async def get_thread(db, thread_id):
        return None

    monkeypatch.setattr(chats, "get_thread", get_thread)

    assert client.get(f"/threads/{THREAD_ID}/messages").status_code == 404
    assert client.post("/chat/stream", json=stream_body()).status_code == 404


@pytest.mark.parametrize("body", [stream_body(role="assistant"), stream_body(text="  ")])
def test_stream_rejects_non_question(client, monkeypatch, body):
    use_thread(monkeypatch, ALICE.id)
    assert client.post("/chat/stream", json=body).status_code == 422


def test_create_thread_belongs_to_current_user(client, monkeypatch):
    calls = []

    async def create_thread(db, user_id, email, project_id=None):
        calls.append((user_id, email))
        return {"id": str(THREAD_ID), "title": None, "updated_at": "2026-11-02T00:00:00+00:00"}

    monkeypatch.setattr(chats, "create_thread", create_thread)

    response = client.post("/threads")

    assert response.status_code == 201
    assert calls == [(ALICE.id, ALICE.email)]
