from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.context import AppContext, get_ctx
from app.modules.listening import service
from app.modules.users.deps import CurrentUser, get_current_user

router = APIRouter(prefix="/api/listening", tags=["listening"])


class SubmitBody(BaseModel):
    answers: dict[str, Any] = Field(default_factory=dict)


@router.get("")
async def list_items(
    language_id: str | None = Query(default=None, alias="languageId"),
    level: str | None = None,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.list_items(ctx, current.user, language_id=language_id, level=level)


@router.get("/{item_id}")
async def get_item(
    item_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.get_item(ctx, current.user, item_id)


@router.post("/{item_id}/submit")
async def submit_item(
    item_id: str,
    body: SubmitBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.submit_item(ctx, current.user, item_id, body.answers)
