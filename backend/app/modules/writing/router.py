from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from app.context import AppContext, get_ctx
from app.modules.users.deps import CurrentUser, get_current_user
from app.modules.writing import service

router = APIRouter(prefix="/api/writing", tags=["writing"])


class SubmitWritingBody(BaseModel):
    promptId: str = Field(min_length=2, max_length=120)
    content: str = Field(min_length=1, max_length=5000)


@router.get("/prompts")
async def list_prompts(
    language_id: str | None = Query(default=None, alias="languageId"),
    level: str | None = None,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.list_prompts(ctx, current.user, language_id=language_id, level=level)


@router.get("/prompts/{prompt_id}")
async def get_prompt(
    prompt_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.get_prompt(ctx, current.user, prompt_id)


@router.post("/submit")
async def submit_writing(
    body: SubmitWritingBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.submit_writing(ctx, current.user, body.promptId, body.content)


@router.get("/submissions")
async def list_submissions(
    prompt_id: str | None = Query(default=None, alias="promptId"),
    language_id: str | None = Query(default=None, alias="languageId"),
    limit: int = Query(default=20, ge=1, le=50),
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return {
        "submissions": await service.list_submissions(
            ctx,
            current.user,
            prompt_id=prompt_id,
            language_id=language_id,
            limit=limit,
        )
    }
