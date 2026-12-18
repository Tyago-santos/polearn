from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.context import AppContext, get_ctx
from app.modules.gamification import service
from app.modules.users.deps import CurrentUser, get_current_user

router = APIRouter(prefix="/api/gamification", tags=["gamification"])
ranking_router = APIRouter(prefix="/api/ranking", tags=["gamification"])


@router.get("/summary")
async def summary(
    ctx: AppContext = Depends(get_ctx), current: CurrentUser = Depends(get_current_user)
) -> dict:
    user = current.user
    return {
        "user": service.serialize_user(ctx, user),
        "weeklyChallenges": service.weekly_challenges_progress(user, ctx.current_week()),
        "achievements": await service.list_achievements(ctx, user),
    }


@router.get("/achievements")
async def achievements(
    ctx: AppContext = Depends(get_ctx), current: CurrentUser = Depends(get_current_user)
) -> dict:
    return {"achievements": await service.list_achievements(ctx, current.user)}


@ranking_router.get("")
async def get_ranking(
    period: Literal["total", "weekly", "monthly"] = "total",
    language_id: str | None = Query(default=None, alias="languageId"),
    level: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.ranking(
        ctx,
        current.user,
        period=period,
        language_id=language_id,
        level=level,
        limit=limit,
    )
