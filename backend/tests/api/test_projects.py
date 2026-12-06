import itertools
import uuid
from datetime import date

import pytest
from fastapi.testclient import TestClient
from postgrest import APIError

from app.auth.dependencies import CurrentUser, get_current_user
from app.database import projects
from app.database.engine import get_engine
from app.database.supabase import get_db
from app.main import app
from app.retrieval import retriever
from app.retrieval.queries import SourcePassage

ALICE = CurrentUser(id=uuid.uuid4(), email="alice@example.com")
BOB = CurrentUser(id=uuid.uuid4(), email="bob@example.com")
QUOTE = "Operating income was $39,834 million."


class Result:
    def __init__(self, data):
        self.data = data


class FakeQuery:
    """Enough of the Supabase query builder to run the real data layer in memory."""

    def __init__(self, db, name):
        self.db, self.name = db, name
        self.filters, self.sort, self.max = {}, None, None
        self.action, self.payload = "select", None

    def select(self, _fields):
        return self

    def eq(self, key, value):
        self.filters[key] = value
        return self

    def order(self, key, desc=False):
        self.sort = (key, desc)
        return self

    def limit(self, count):
        self.max = count
        return self

    def insert(self, row):
        self.action, self.payload = "insert", row
        return self

    def upsert(self, row):
        self.action, self.payload = "upsert", row
        return self

    def update(self, changes):
        self.action, self.payload = "update", changes
        return self

    def delete(self):
        self.action = "delete"
        return self

    async def execute(self):
        rows = self.db.tables.setdefault(self.name, [])
        if self.action in ("insert", "upsert"):
            stamp = f"{next(self.db.clock):06}"
            row = {"id": str(uuid.uuid4()), "created_at": stamp, "updated_at": stamp}
            row |= {"notes": ""} if self.name == "projects" else {}
            row |= {"title": None} if self.name == "chat_threads" else {}
            row |= self.payload
            rows.append(row)
            return Result([row])
        matches = [r for r in rows if all(r[k] == v for k, v in self.filters.items())]
        if self.action == "update":
            for row in matches:
                row.update(self.payload)
        if self.action == "delete":
            self.db.tables[self.name] = [r for r in rows if r not in matches]
        if self.sort:
            matches = sorted(matches, key=lambda r: r[self.sort[0]], reverse=self.sort[1])
        return Result(matches[: self.max] if self.max else matches)


class FakeDb:
    def __init__(self):
        self.tables = {}
        self.clock = itertools.count(1)

    def table(self, name):
        return FakeQuery(self, name)


@pytest.fixture
def db():
    return FakeDb()


@pytest.fixture
def chunk(db, monkeypatch):
    """A shared chunk; set its "owner" to make it someone's private filing."""
    row = {
        "id": str(uuid.uuid4()),
        "content": f"| AWS | | |\n{QUOTE} Other text.",
        "page": 67,
        "section": "Item 8.",
        "owner": None,
    }
    db.tables["document_chunks"] = [row]

    async def neighbors(engine, chunk_id, before, after, user_id):
        # As visible_to does in SQL: shared chunks, and private ones only for their owner.
        return [
            SourcePassage(
                chunk_id=r["id"], document_id=uuid.uuid4(), chunk_index=0, ticker="AMZN", fiscal_year=2024,
                form="10-K", filing_date=date(2025, 2, 7), section=r["section"], page=r["page"],
                source_url="https://www.sec.gov/x.htm", content=r["content"],
            )
            for r in db.tables["document_chunks"]
            if r["id"] == str(chunk_id) and r["owner"] in (None, user_id)
        ]

    monkeypatch.setattr(retriever, "neighbors", neighbors)
    return row


@pytest.fixture
def client(db):
    app.dependency_overrides[get_current_user] = lambda: ALICE
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_engine] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()


def as_bob():
    app.dependency_overrides[get_current_user] = lambda: BOB


def new_project(client, name="AI spend"):
    return client.post("/projects", json={"name": name}).json()


def pin_body(chunk, quote=QUOTE, **extra):
    return {"chunkId": chunk["id"], "quote": quote, **extra}


def test_project_lifecycle(client):
    project = new_project(client, "  AI spend  ")
    assert set(project) == {"id", "name", "notes", "created_at", "updated_at"}
    assert project["name"] == "AI spend"
    url = f"/projects/{project['id']}"

    assert client.patch(url, json={"notes": "Check capex."}).json()["notes"] == "Check capex."
    assert client.get(url).json()["name"] == "AI spend"
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_projects_list_newest_update_first(client, monkeypatch):
    first, second = new_project(client, "One"), new_project(client, "Two")
    assert [p["id"] for p in client.get("/projects").json()] == [second["id"], first["id"]]
    client.patch(f"/projects/{first['id']}", json={"name": "One again"})
    assert client.get("/projects").json()[0]["id"] == first["id"]


@pytest.mark.parametrize("body", [{"name": "   "}, {"name": "x" * 121}, {"name": ""}, {}])
def test_create_rejects_bad_names(client, body):
    assert client.post("/projects", json=body).status_code == 422


def test_patch_rejects_blank_name_and_long_notes(client):
    url = f"/projects/{new_project(client)['id']}"
    assert client.patch(url, json={"name": " "}).status_code == 422
    assert client.patch(url, json={"notes": "x" * 20_001}).status_code == 422


def test_patch_with_explicit_null_changes_nothing(client):
    project = new_project(client)
    response = client.patch(f"/projects/{project['id']}", json={"name": None})
    assert response.status_code == 200
    assert response.json()["name"] == project["name"]
    assert response.json()["updated_at"] == project["updated_at"]


def test_other_users_project_is_404_everywhere(client, chunk):
    project = new_project(client)
    url = f"/projects/{project['id']}"
    pin = client.post(f"{url}/pins", json=pin_body(chunk)).json()

    as_bob()

    assert client.get("/projects").json() == []
    assert client.get(url).status_code == 404
    assert client.patch(url, json={"name": "Mine now"}).status_code == 404
    assert client.patch(url, json={}).status_code == 404
    assert client.delete(url).status_code == 404
    assert client.get(f"{url}/pins").status_code == 404
    assert client.post(f"{url}/pins", json=pin_body(chunk)).status_code == 404
    assert client.delete(f"{url}/pins/{pin['id']}").status_code == 404
    assert client.get("/threads", params={"projectId": project["id"]}).status_code == 404
    assert client.post("/threads", json={"projectId": project["id"]}).status_code == 404


def test_cannot_delete_a_pin_through_another_project(client, chunk):
    first, second = new_project(client), new_project(client)
    pin = client.post(f"/projects/{first['id']}/pins", json=pin_body(chunk)).json()

    assert client.delete(f"/projects/{second['id']}/pins/{pin['id']}").status_code == 404
    assert len(client.get(f"/projects/{first['id']}/pins").json()) == 1


def test_threads_carry_and_filter_by_project(client):
    project = new_project(client)
    loose = client.post("/threads").json()
    inside = client.post("/threads", json={"projectId": project["id"]}).json()

    assert loose["project_id"] is None
    assert inside["project_id"] == project["id"]
    assert len(client.get("/threads").json()) == 2
    filtered = client.get("/threads", params={"projectId": project["id"]}).json()
    assert [thread["id"] for thread in filtered] == [inside["id"]]


def test_pin_labels_come_from_the_stored_chunk(client, chunk):
    project = new_project(client)
    forged = pin_body(chunk) | {"company": "Fake Inc", "filing": "Forged", "location": "p. 1"}

    response = client.post(f"/projects/{project['id']}/pins", json=forged)

    assert response.status_code == 201
    pin = response.json()
    assert set(pin) == set(projects.PIN_FIELDS)
    assert (pin["company"], pin["filing"], pin["location"]) == ("Amazon", "FY2024 10-K", "p. 67")


def test_pin_falls_back_to_section_without_a_page(client, chunk):
    chunk["page"] = None
    pin = client.post(f"/projects/{new_project(client)['id']}/pins", json=pin_body(chunk)).json()
    assert pin["location"] == "Item 8."


def test_pins_list_newest_first_and_skip_duplicates(client, chunk):
    url = f"/projects/{new_project(client)['id']}/pins"
    first = client.post(url, json=pin_body(chunk)).json()
    assert client.post(url, json=pin_body(chunk)).json()["id"] == first["id"]
    second = client.post(url, json=pin_body(chunk, "| AWS | | |")).json()

    assert [p["id"] for p in client.get(url).json()] == [second["id"], first["id"]]


def test_pin_race_returns_the_winning_pin(client, chunk, monkeypatch):
    url = f"/projects/{new_project(client)['id']}/pins"
    winner = client.post(url, json=pin_body(chunk)).json()
    real_find, real_execute = projects.find_pin, FakeQuery.execute
    finds = []

    async def find_pin(*args):
        finds.append(args)
        return None if len(finds) == 1 else await real_find(*args)

    async def execute(self):
        if self.action == "insert":
            raise APIError({"code": projects.UNIQUE_VIOLATION, "message": "duplicate key"})
        return await real_execute(self)

    monkeypatch.setattr(projects, "find_pin", find_pin)
    monkeypatch.setattr(FakeQuery, "execute", execute)

    assert client.post(url, json=pin_body(chunk)).json()["id"] == winner["id"]


def test_pin_rejects_unknown_chunk_and_invented_quote(client, chunk):
    url = f"/projects/{new_project(client)['id']}/pins"
    unknown = {"chunkId": str(uuid.uuid4()), "quote": QUOTE}

    assert client.post(url, json=unknown).status_code == 422
    assert client.post(url, json=pin_body(chunk, "Operating income doubled.")).status_code == 422
    assert client.post(url, json=pin_body(chunk, "  ")).status_code == 422
    assert client.post(url, json=pin_body(chunk, "x" * 2_001)).status_code == 422
    assert client.get(url).json() == []


def test_pin_from_another_users_private_filing_fails_like_an_unknown_chunk(client, chunk):
    url = f"/projects/{new_project(client)['id']}/pins"
    chunk["owner"] = BOB.id
    response = client.post(url, json=pin_body(chunk))
    unknown = client.post(url, json={"chunkId": str(uuid.uuid4()), "quote": QUOTE})
    assert (response.status_code, response.json()) == (unknown.status_code, unknown.json())
    assert response.status_code == 422
    chunk["owner"] = ALICE.id
    assert client.post(url, json=pin_body(chunk)).status_code == 201


def test_pin_accepts_own_thread_but_not_someone_elses(client, chunk, db):
    url = f"/projects/{new_project(client)['id']}/pins"
    thread = client.post("/threads").json()

    pin = client.post(url, json=pin_body(chunk, threadId=thread["id"])).json()
    assert pin["thread_id"] == thread["id"]

    db.tables["chat_threads"][0]["user_id"] = str(BOB.id)
    response = client.post(url, json=pin_body(chunk, "| AWS | | |", threadId=thread["id"]))
    assert response.status_code == 404
    assert client.post(url, json=pin_body(chunk, threadId=str(uuid.uuid4()))).status_code == 404


def test_delete_thread_removes_it_for_its_owner_only(client):
    thread = client.post("/threads").json()
    url = f"/threads/{thread['id']}"

    as_bob()
    assert client.delete(url).status_code == 404

    app.dependency_overrides[get_current_user] = lambda: ALICE
    assert client.delete(url).status_code == 204
    assert client.get("/threads").json() == []
    assert client.delete(url).status_code == 404


CHART = {"title": "Revenue", "unit": "USD millions", "bars": [{"label": "AWS", "value": 1.0, "citation": 1}]}


def add_message(db, thread_id, role="assistant", chart=CHART):
    parts = [{"type": "data-citations", "id": "citations", "data": {"citations": [], "chart": chart}}]
    row = {"id": str(uuid.uuid4()), "thread_id": thread_id, "role": role, "parts": parts}
    db.tables.setdefault("chat_messages", []).append(row)
    return row


def test_chart_pin_copies_the_stored_chart(client, db):
    url = f"/projects/{new_project(client)['id']}/charts"
    thread = client.post("/threads").json()
    message = add_message(db, thread["id"])

    response = client.post(url, json={"messageId": message["id"], "chart": {"title": "Forged"}})

    assert response.status_code == 201
    pin = response.json()
    assert set(pin) == set(projects.CHART_PIN_FIELDS)
    assert (pin["chart"], pin["thread_id"], pin["message_id"]) == (CHART, thread["id"], message["id"])
    assert client.post(url, json={"messageId": message["id"]}).json()["id"] == pin["id"]
    second = client.post(url, json={"messageId": add_message(db, thread["id"])["id"]}).json()
    assert [p["id"] for p in client.get(url).json()] == [second["id"], pin["id"]]

    assert client.delete(f"{url}/{pin['id']}").status_code == 204
    assert [p["id"] for p in client.get(url).json()] == [second["id"]]


def test_chart_pin_rejects_other_users_and_chartless_answers(client, db):
    project = new_project(client)
    url = f"/projects/{project['id']}/charts"
    thread = client.post("/threads").json()
    message = add_message(db, thread["id"])
    pin = client.post(url, json={"messageId": message["id"]}).json()

    assert client.post(url, json={"messageId": str(uuid.uuid4())}).status_code == 404
    # A user message's parts come from the browser, so a chart there is never trusted.
    forged = add_message(db, thread["id"], role="user")
    assert client.post(url, json={"messageId": forged["id"]}).status_code == 404
    chartless = add_message(db, thread["id"], chart=None)
    assert client.post(url, json={"messageId": chartless["id"]}).status_code == 422

    as_bob()
    assert client.get(url).status_code == 404
    assert client.post(url, json={"messageId": message["id"]}).status_code == 404
    assert client.delete(f"{url}/{pin['id']}").status_code == 404
    own = client.post("/projects", json={"name": "Bob's"}).json()
    response = client.post(f"/projects/{own['id']}/charts", json={"messageId": message["id"]})
    assert response.status_code == 404
