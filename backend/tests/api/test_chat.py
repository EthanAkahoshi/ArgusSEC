import json
import uuid

import pytest
from fastapi.testclient import TestClient

from app.auth.dependencies import CurrentUser, get_current_user
from app.chat import orchestrator
from app.database import chats
from app.database.supabase import get_db
from app.main import app

ALICE = CurrentUser(id=uuid.uuid4(), email="alice@example.com")
BOB_ID = uuid.uuid4()
THREAD_ID = uuid.uuid4()


@pytest.fixture
def client(monkeypatch):
    app.dependency_overrides[get_current_user] = lambda: ALICE
    app.dependency_overrides[get_db] = lambda: None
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


def test_stream_sends_reply_then_saves_turn(client, monkeypatch):
    use_thread(monkeypatch, ALICE.id)
    saved = []

    async def save_turn(db, thread, user_message, assistant_message):
        saved.append((user_message, assistant_message))

    monkeypatch.setattr(chats, "save_turn", save_turn)

    response = client.post("/chat/stream", json=stream_body())

    assert response.status_code == 200
    assert response.headers["x-vercel-ai-ui-message-stream"] == "v1"
    chunks = parse_stream(response.text)
    assert [c["type"] for c in chunks[:2]] == ["start", "text-start"]
    assert [c["type"] for c in chunks[-2:]] == ["text-end", "finish"]
    reply = "".join(c["delta"] for c in chunks if c["type"] == "text-delta")
    assert "What was Apple's revenue?" in reply

    [(user_message, assistant_message)] = saved
    # PostgREST bulk inserts use the union of columns, so both rows must carry the same keys.
    assert user_message.keys() == assistant_message.keys()
    assert user_message["role"] == "user"
    assert user_message["content"] == "What was Apple's revenue?"
    assert user_message["parts"] == [{"type": "text", "text": "What was Apple's revenue?"}]
    assert assistant_message["role"] == "assistant"
    assert assistant_message["content"] == reply
    assert assistant_message["id"] == chunks[0]["messageId"]
    assert user_message["created_at"] < assistant_message["created_at"]


def test_other_users_thread_is_403(client, monkeypatch):
    use_thread(monkeypatch, BOB_ID)

    async def must_not_run(*args):
        raise AssertionError("touched another user's thread")

    monkeypatch.setattr(chats, "list_messages", must_not_run)
    monkeypatch.setattr(chats, "save_turn", must_not_run)

    assert client.get(f"/threads/{THREAD_ID}/messages").status_code == 403
    assert client.post("/chat/stream", json=stream_body()).status_code == 403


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

    async def create_thread(db, user_id, email):
        calls.append((user_id, email))
        return {"id": str(THREAD_ID), "title": None, "updated_at": "2026-11-02T00:00:00+00:00"}

    monkeypatch.setattr(chats, "create_thread", create_thread)

    response = client.post("/threads")

    assert response.status_code == 201
    assert calls == [(ALICE.id, ALICE.email)]
