from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.context import AppContext, get_ctx
from app.core.errors import BadRequestError
from app.modules.learning import service
from app.modules.users.deps import CurrentUser, get_current_user

lessons_router = APIRouter(prefix="/api/lessons", tags=["learning"])
sessions_router = APIRouter(prefix="/api/sessions", tags=["learning"])


class SubmitSessionBody(BaseModel):
    answers: list[dict[str, Any]] = Field(default_factory=list, max_length=50)
    durationSeconds: int | None = Field(default=None, ge=0, le=86400)


@lessons_router.get("")
async def list_lessons(
    language_id: str | None = Query(default=None, alias="languageId"),
    level: str | None = None,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    language = language_id or current.user.get("activeLanguageId")
    if not language:
        raise BadRequestError("Selecione um idioma para ver as lições.", code="language_not_selected")
    return await service.list_lessons(ctx, current.user, language, level)


@lessons_router.get("/{lesson_id}")
async def get_lesson(
    lesson_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.get_lesson(ctx, current.user, lesson_id)


@lessons_router.post("/{lesson_id}/start")
async def start_lesson(
    lesson_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.start_lesson_session(ctx, current.user, lesson_id)


@sessions_router.post("/{session_id}/submit")
async def submit_session(
    session_id: str,
    body: SubmitSessionBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.submit_session(
        ctx,
        current.user,
        session_id,
        body.answers,
        duration_seconds=body.durationSeconds,
    )
