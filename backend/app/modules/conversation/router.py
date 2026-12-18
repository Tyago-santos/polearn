from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.context import AppContext, get_ctx
from app.modules.conversation import service
from app.modules.users.deps import CurrentUser, get_current_user

router = APIRouter(prefix="/api/conversation", tags=["conversation"])


class CreateSessionBody(BaseModel):
    scenarioId: str = Field(min_length=2, max_length=80)


class MessageBody(BaseModel):
    content: str = Field(min_length=1, max_length=2000)


@router.get("/scenarios")
async def list_scenarios(
    language_id: str | None = Query(default=None, alias="languageId"),
    level: str | None = None,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.list_scenarios(
        ctx, current.user, language_id=language_id, level=level
    )


@router.get("/sessions")
async def list_sessions(
    language_id: str | None = Query(default=None, alias="languageId"),
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return {
        "sessions": await service.list_sessions(ctx, current.user, language_id=language_id)
    }


@router.post("/sessions")
async def create_session(
    body: CreateSessionBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.create_session(ctx, current.user, body.scenarioId)


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.get_session(ctx, current.user, session_id)


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.delete_session(ctx, current.user, session_id)


@router.post("/sessions/{session_id}/messages")
async def send_message(
    session_id: str,
    body: MessageBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.send_message(ctx, current.user, session_id, body.content)


@router.post("/sessions/{session_id}/evaluate")
async def evaluate_session(
    session_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.evaluate_session(ctx, current.user, session_id)
