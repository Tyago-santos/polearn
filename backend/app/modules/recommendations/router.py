from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.context import AppContext, get_ctx
from app.core.errors import BadRequestError
from app.modules.recommendations import service
from app.modules.users.deps import CurrentUser, get_current_user

router = APIRouter(prefix="/api", tags=["recommendations"])


@router.get("/dashboard")
async def dashboard(
    ctx: AppContext = Depends(get_ctx), current: CurrentUser = Depends(get_current_user)
) -> dict:
    return await service.get_dashboard(ctx, current.user)


@router.get("/recommendations")
async def recommendations(
    language_id: str | None = Query(default=None, alias="languageId"),
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    lang = language_id or current.user.get("activeLanguageId")
    if not lang:
        raise BadRequestError("Selecione um idioma para continuar.", code="language_not_selected")
    return {
        "languageId": lang,
        "recommendations": await service.build_recommendations(ctx, current.user, lang, limit=6),
    }
