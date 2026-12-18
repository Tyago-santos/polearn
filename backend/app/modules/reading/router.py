from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.context import AppContext, get_ctx
from app.modules.reading import service
from app.modules.users.deps import CurrentUser, get_current_user

router = APIRouter(prefix="/api/reading", tags=["reading"])

Cefr = str


class AdaptBody(BaseModel):
    level: str | None = Field(default=None, max_length=2)


class SubmitBody(BaseModel):
    answers: dict[str, Any] = Field(default_factory=dict)


@router.get("")
async def list_texts(
    language_id: str | None = Query(default=None, alias="languageId"),
    level: str | None = None,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.list_texts(ctx, current.user, language_id=language_id, level=level)


@router.get("/{text_id}")
async def get_text(
    text_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.get_text(ctx, current.user, text_id)


@router.post("/{text_id}/adapt")
async def adapt_text(
    text_id: str,
    body: AdaptBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.adapt_text(ctx, current.user, text_id, body.level)


@router.post("/{text_id}/submit")
async def submit_text(
    text_id: str,
    body: SubmitBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.submit_text(ctx, current.user, text_id, body.answers)
