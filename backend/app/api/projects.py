import uuid
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import AliasChoices, BaseModel, Field, StringConstraints
from supabase import AsyncClient

from app.api.chat import Db, Engine, User
from app.auth.dependencies import CurrentUser
from app.database import chats, projects
from app.grounding.validator import normalized

router = APIRouter()

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Notes = Annotated[str, StringConstraints(max_length=20_000)]
Quote = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2_000)]


class NewThread(BaseModel):
    project_id: uuid.UUID | None = Field(
        default=None, validation_alias=AliasChoices("projectId", "project_id")
    )


class NewProject(BaseModel):
    name: Name


class ProjectChanges(BaseModel):
    name: Name | None = None
    notes: Notes | None = None


class NewPin(BaseModel):
    chunk_id: uuid.UUID = Field(validation_alias=AliasChoices("chunkId", "chunk_id"))
    quote: Quote
    thread_id: uuid.UUID | None = Field(
        default=None, validation_alias=AliasChoices("threadId", "thread_id")
    )


class NewChartPin(BaseModel):
    message_id: uuid.UUID = Field(validation_alias=AliasChoices("messageId", "message_id"))


async def owned_project(db: AsyncClient, project_id: uuid.UUID, user: CurrentUser) -> chats.Row:
    project = await projects.get_project(db, project_id, user.id)
    if project is None:
        raise HTTPException(404, "Project not found")
    return project


def quoted_in(quote: str, content: str) -> bool:
    # Same test as citations: a pin must not show words the filing doesn't contain.
    content = normalized(content)
    lines = [line for line in map(normalized, quote.splitlines()) if line]
    return bool(lines) and all(line in content for line in lines)


@router.get("/threads")
async def list_threads(
    user: User,
    db: Db,
    project_id: Annotated[uuid.UUID | None, Query(alias="projectId")] = None,
) -> list[chats.Row]:
    if project_id:
        await owned_project(db, project_id, user)
    return await chats.list_threads(db, user.id, project_id)


@router.post("/threads", status_code=201)
async def create_thread(user: User, db: Db, body: NewThread | None = None) -> chats.Row:
    project_id = body.project_id if body else None
    if project_id:
        await owned_project(db, project_id, user)
    return await chats.create_thread(db, user.id, user.email, project_id)


@router.get("/projects")
async def list_projects(user: User, db: Db) -> list[chats.Row]:
    return await projects.list_projects(db, user.id)


@router.post("/projects", status_code=201)
async def create_project(body: NewProject, user: User, db: Db) -> chats.Row:
    return await projects.create_project(db, user.id, user.email, body.name)


@router.get("/projects/{project_id}")
async def get_project(project_id: uuid.UUID, user: User, db: Db) -> chats.Row:
    return await owned_project(db, project_id, user)


@router.patch("/projects/{project_id}")
async def update_project(
    project_id: uuid.UUID, body: ProjectChanges, user: User, db: Db
) -> chats.Row:
    changes = body.model_dump(exclude_none=True)
    if not changes:
        return await owned_project(db, project_id, user)
    project = await projects.update_project(db, project_id, user.id, changes)
    if project is None:
        raise HTTPException(404, "Project not found")
    return project


@router.delete("/projects/{project_id}", status_code=204)
async def delete_project(project_id: uuid.UUID, user: User, db: Db) -> Response:
    if not await projects.delete_project(db, project_id, user.id):
        raise HTTPException(404, "Project not found")
    return Response(status_code=204)


@router.get("/projects/{project_id}/pins")
async def list_pins(project_id: uuid.UUID, user: User, db: Db) -> list[chats.Row]:
    await owned_project(db, project_id, user)
    return await projects.list_pins(db, project_id)


@router.post("/projects/{project_id}/pins", status_code=201)
async def create_pin(
    project_id: uuid.UUID, body: NewPin, user: User, db: Db, engine: Engine
) -> chats.Row:
    await owned_project(db, project_id, user)
    if body.thread_id:
        thread = await chats.get_thread(db, body.thread_id)
        if thread is None or thread["user_id"] != str(user.id):
            raise HTTPException(404, "Thread not found")
    # Another user's private passage gets the same answer as one that doesn't exist.
    passage = await projects.get_passage(engine, body.chunk_id, user.id)
    if passage is None:
        raise HTTPException(422, "That passage no longer exists")
    if not quoted_in(body.quote, passage["content"]):
        raise HTTPException(422, "The quote isn't in that passage")
    return await projects.create_pin(
        db, project_id, body.chunk_id, body.quote, body.thread_id, passage
    )


@router.delete("/projects/{project_id}/pins/{pin_id}", status_code=204)
async def delete_pin(project_id: uuid.UUID, pin_id: uuid.UUID, user: User, db: Db) -> Response:
    await owned_project(db, project_id, user)
    if not await projects.delete_pin(db, project_id, pin_id):
        raise HTTPException(404, "Pin not found")
    return Response(status_code=204)


@router.get("/projects/{project_id}/charts")
async def list_chart_pins(project_id: uuid.UUID, user: User, db: Db) -> list[chats.Row]:
    await owned_project(db, project_id, user)
    return await projects.list_chart_pins(db, project_id)


@router.post("/projects/{project_id}/charts", status_code=201)
async def create_chart_pin(
    project_id: uuid.UUID, body: NewChartPin, user: User, db: Db
) -> chats.Row:
    """The chart is copied from the stored answer; the browser only says which answer."""
    await owned_project(db, project_id, user)
    message = await projects.get_answer(db, body.message_id)
    thread = message and await chats.get_thread(db, uuid.UUID(message["thread_id"]))
    if not thread or thread["user_id"] != str(user.id):
        raise HTTPException(404, "Answer not found")
    chart = projects.answer_chart(message)
    if chart is None:
        raise HTTPException(422, "That answer has no chart")
    return await projects.create_chart_pin(db, project_id, message, chart)


@router.delete("/projects/{project_id}/charts/{pin_id}", status_code=204)
async def delete_chart_pin(
    project_id: uuid.UUID, pin_id: uuid.UUID, user: User, db: Db
) -> Response:
    await owned_project(db, project_id, user)
    if not await projects.delete_chart_pin(db, project_id, pin_id):
        raise HTTPException(404, "Pin not found")
    return Response(status_code=204)
