from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.context import AppContext, get_ctx
from app.modules.users import service
from app.modules.users.deps import CurrentUser, get_current_user

router = APIRouter(prefix="/api", tags=["users"])

Cefr = Literal["A1", "A2", "B1", "B2", "C1", "C2"]


class UpdateMeBody(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=60)
    dailyGoalXP: int | None = Field(default=None, ge=10, le=1000)
    photoURL: str | None = Field(default=None, max_length=500)


class EnrollBody(BaseModel):
    languageId: str = Field(min_length=2, max_length=10)
    level: Cefr
    targetLevel: Cefr | None = None


class ActiveLanguageBody(BaseModel):
    languageId: str = Field(min_length=2, max_length=10)


class UpdateLevelBody(BaseModel):
    level: Cefr
    targetLevel: Cefr | None = None


class PlacementBody(BaseModel):
    answers: dict[str, str]


@router.get("/me")
async def get_me(
    ctx: AppContext = Depends(get_ctx), current: CurrentUser = Depends(get_current_user)
) -> dict:
    return await service.get_me(ctx, current.user)


@router.patch("/me")
async def update_me(
    body: UpdateMeBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.update_me(ctx, current.user, body.model_dump(exclude_unset=True))


@router.get("/me/languages")
async def list_my_languages(
    ctx: AppContext = Depends(get_ctx), current: CurrentUser = Depends(get_current_user)
) -> dict:
    return {"languages": await service.list_enrollments(ctx, current.user["id"])}


@router.get("/languages")
async def list_languages(ctx: AppContext = Depends(get_ctx)) -> dict:
    return {"languages": await service.list_languages(ctx)}


@router.post("/me/languages")
async def enroll(
    body: EnrollBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.enroll_language(
        ctx, current.user, body.languageId, body.level, body.targetLevel
    )


@router.post("/me/active-language")
async def set_active_language(
    body: ActiveLanguageBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.set_active_language(ctx, current.user, body.languageId)


@router.patch("/me/languages/{language_id}")
async def update_level(
    language_id: str,
    body: UpdateLevelBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.update_level(ctx, current.user, language_id, body.level, body.targetLevel)


@router.get("/placement/{language_id}")
async def placement_test(
    language_id: str, current: CurrentUser = Depends(get_current_user)
) -> dict:
    _ = current
    return service.get_placement_test(language_id)


@router.post("/placement/{language_id}")
async def submit_placement(
    language_id: str,
    body: PlacementBody,
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    _ = current
    return service.submit_placement(language_id, body.answers)
