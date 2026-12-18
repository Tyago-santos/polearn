from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.context import AppContext, get_ctx
from app.modules.exercises import service
from app.modules.users.deps import CurrentUser, get_current_user

router = APIRouter(prefix="/api/practice", tags=["exercises"])

ExerciseType = Literal[
    "multiple_choice",
    "fill_blank",
    "order_words",
    "translate",
    "identify_error",
    "matching",
    "drag_drop",
]


class PracticeBody(BaseModel):
    languageId: str | None = Field(default=None, max_length=10)
    topic: str | None = Field(default=None, max_length=80)
    level: Literal["A1", "A2", "B1", "B2", "C1", "C2"] | None = None
    count: int = Field(default=5, ge=1, le=10)
    types: list[ExerciseType] | None = Field(default=None, max_length=7)


@router.post("/generate")
async def generate_practice(
    body: PracticeBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.create_practice_session(
        ctx,
        current.user,
        language_id=body.languageId,
        topic=body.topic,
        level=body.level,
        count=body.count,
        types=body.types,
    )
