from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import Depends, Request

from app.context import AppContext, get_ctx
from app.core.auth import AuthUser
from app.core.errors import UnauthorizedError
from app.modules.users.service import ensure_user


@dataclass
class CurrentUser:
    auth: AuthUser
    user: dict[str, Any]


async def get_auth_user(request: Request, ctx: AppContext = Depends(get_ctx)) -> AuthUser:
    header = request.headers.get("authorization") or ""
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise UnauthorizedError("Autenticação obrigatória. Envie o token no cabeçalho Authorization.")
    return await ctx.auth.verify(token.strip())


async def get_current_user(
    ctx: AppContext = Depends(get_ctx), auth: AuthUser = Depends(get_auth_user)
) -> CurrentUser:
    user = await ensure_user(ctx, auth)
    return CurrentUser(auth=auth, user=user)
