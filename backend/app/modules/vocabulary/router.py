from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.context import AppContext, get_ctx
from app.core.errors import BadRequestError
from app.modules.users.deps import CurrentUser, get_current_user
from app.modules.vocabulary import service

router = APIRouter(prefix="/api/vocabulary", tags=["vocabulary"])


class SaveWordBody(BaseModel):
    vocabularyId: str | None = Field(default=None, max_length=120)
    word: str | None = Field(default=None, max_length=80)
    translation: str | None = Field(default=None, max_length=160)
    pronunciation: str | None = Field(default=None, max_length=120)
    definition: str | None = Field(default=None, max_length=400)
    examples: list[str] | None = Field(default=None, max_length=5)
    category: str | None = Field(default=None, max_length=40)
    level: Literal["A1", "A2", "B1", "B2", "C1", "C2"] | None = None
    languageId: str | None = Field(default=None, max_length=10)


class UpdateItemBody(BaseModel):
    favorite: bool | None = None
    translation: str | None = Field(default=None, max_length=160)


class ReviewBody(BaseModel):
    grade: Literal["again", "hard", "good", "easy"]


class CompleteReviewBody(BaseModel):
    languageId: str | None = Field(default=None, max_length=10)
    reviewedCount: int = Field(ge=0, le=200)


@router.get("")
async def get_vocabulary(
    language_id: str | None = Query(default=None, alias="languageId"),
    level: str | None = None,
    category: str | None = None,
    search: str | None = Query(default=None, max_length=80),
    favorites: bool = False,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.get_vocabulary(
        ctx,
        current.user,
        language_id=language_id,
        level=level,
        category=category,
        search=search,
        favorites_only=favorites,
    )


@router.post("/items")
async def add_item(
    body: SaveWordBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    data = body.model_dump(exclude_none=True)
    if data.get("vocabularyId") and not data.get("word"):
        return await service.save_catalog_word(ctx, current.user, data["vocabularyId"])
    if not data.get("word") or not data.get("translation"):
        raise BadRequestError("Informe vocabularyId ou word e translation para adicionar uma palavra.")
    return await service.add_custom_word(ctx, current.user, data)


@router.patch("/items/{vocabulary_id}")
async def update_item(
    vocabulary_id: str,
    body: UpdateItemBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.update_user_item(
        ctx, current.user, vocabulary_id, body.model_dump(exclude_unset=True)
    )


@router.delete("/items/{vocabulary_id}")
async def delete_item(
    vocabulary_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.delete_user_item(ctx, current.user, vocabulary_id)


@router.get("/review")
async def review_cards(
    language_id: str | None = Query(default=None, alias="languageId"),
    limit: int = Query(default=20, ge=1, le=50),
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.get_review_cards(
        ctx, current.user, language_id=language_id, limit=limit
    )


@router.post("/review/complete")
async def finish_review(
    body: CompleteReviewBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.complete_review(
        ctx, current.user, language_id=body.languageId, reviewed_count=body.reviewedCount
    )


@router.post("/items/{vocabulary_id}/review")
async def review_item(
    vocabulary_id: str,
    body: ReviewBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.review_card(ctx, current.user, vocabulary_id, body.grade)
