from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.context import AppContext, get_ctx
from app.modules.teacher import service
from app.modules.users.deps import CurrentUser, get_current_user

router = APIRouter(prefix="/api/teacher", tags=["teacher"])

TeacherMode = Literal["duvidas", "professor", "corretor", "conversacao", "exercicios", "preparacao"]


class CreateConversationBody(BaseModel):
    mode: TeacherMode = "duvidas"
    title: str | None = Field(default=None, max_length=80)


class SendMessageBody(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


@router.get("/modes")
async def modes(current: CurrentUser = Depends(get_current_user)) -> dict:
    _ = current
    return {"modes": service.TEACHER_MODES}


@router.get("/conversations")
async def list_conversations(
    ctx: AppContext = Depends(get_ctx), current: CurrentUser = Depends(get_current_user)
) -> dict:
    return {"conversations": await service.list_conversations(ctx, current.user)}


@router.post("/conversations")
async def create_conversation(
    body: CreateConversationBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.create_conversation(ctx, current.user, body.mode, body.title)


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.get_conversation(ctx, current.user, conversation_id)


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.delete_conversation(ctx, current.user, conversation_id)


@router.post("/conversations/{conversation_id}/messages")
async def send_message(
    conversation_id: str,
    body: SendMessageBody,
    ctx: AppContext = Depends(get_ctx),
    current: CurrentUser = Depends(get_current_user),
) -> dict:
    return await service.send_message(ctx, current.user, conversation_id, body.content)
