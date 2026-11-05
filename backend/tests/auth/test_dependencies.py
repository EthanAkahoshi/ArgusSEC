import uuid
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from supabase_auth.errors import AuthApiError

from app.database import chats
from app.database.supabase import get_db
from app.main import app

USER_ID = uuid.uuid4()


class FakeAuth:
    def __init__(self, result):
        self.result = result
        self.tokens = []

    async def get_user(self, token):
        self.tokens.append(token)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.fixture
def use_auth(monkeypatch):
    async def list_threads(db, user_id, project_id=None):
        return [{"user_id": str(user_id)}]

    monkeypatch.setattr(chats, "list_threads", list_threads)

    def install(result):
        auth = FakeAuth(result)
        app.dependency_overrides[get_db] = lambda: SimpleNamespace(auth=auth)
        return auth

    yield install
    app.dependency_overrides.clear()


def test_missing_token_is_401(use_auth):
    use_auth(None)
    response = TestClient(app).get("/threads")
    assert response.status_code == 401


@pytest.mark.parametrize("result", [None, AuthApiError("invalid JWT", 401, "bad_jwt")])
def test_rejected_token_is_401(use_auth, result):
    use_auth(result)
    response = TestClient(app).get("/threads", headers={"Authorization": "Bearer bad"})
    assert response.status_code == 401


def test_valid_token_resolves_user(use_auth):
    user = SimpleNamespace(id=str(USER_ID), email="alice@example.com")
    auth = use_auth(SimpleNamespace(user=user))

    response = TestClient(app).get("/threads", headers={"Authorization": "Bearer good"})

    assert response.status_code == 200
    assert response.json() == [{"user_id": str(USER_ID)}]
    assert auth.tokens == ["good"]
