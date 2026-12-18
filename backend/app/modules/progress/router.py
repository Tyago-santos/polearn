from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.context import AppContext, get_ctx
from app.core.errors import BadRequestError
from app.modules.progress import service
from app.modules.users.deps import CurrentUser, get_current_user

router = APIRouter(prefix="/api/progress", tags=["progress"])


def _language_id(current: CurrentUser, language_id: str | None) -> str:
    lang = language_id or current.user.get("activeLanguageId")
    if not lang:
        raise BadRequestError("Selecione um idioma para continuar.", code="language_not_selected")
    return lang


@router.get("/overview")
async def overview(
    language_id: str | None = Query(default=None, alias="languageId"),
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.get_overview(ctx, current.user, _language_id(current, language_id))


@router.get("/mastery")
async def mastery(
    language_id: str | None = Query(default=None, alias="languageId"),
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    lang = _language_id(current, language_id)
    progress = await service.get_progress_doc(ctx, current.user["id"], lang)
    return {
        "languageId": lang,
        "topics": service.serialize_topics(progress),
        "weakTopics": service.weak_topics(progress),
        "recurringErrors": service.recurring_errors(progress),
    }


@router.get("/history")
async def history(
    language_id: str | None = Query(default=None, alias="languageId"),
    activity_type: str | None = Query(default=None, alias="activityType"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.session_history(
        ctx,
        current.user["id"],
        language_id=language_id,
        activity_type=activity_type,
        limit=limit,
        offset=offset,
    )
