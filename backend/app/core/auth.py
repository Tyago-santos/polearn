from __future__ import annotations

import asyncio
import base64
import json
from dataclasses import dataclass
from typing import Protocol

from app.config import Settings
from app.core.errors import UnauthorizedError
from app.core.firebase import ensure_firebase_app


@dataclass(frozen=True)
class AuthUser:
    uid: str
    email: str | None = None
    name: str | None = None
    picture: str | None = None
    provider: str = "firebase"


class AuthVerifier(Protocol):
    async def verify(self, token: str) -> AuthUser: ...


class DevTokenVerifier:
    """Token de desenvolvimento: 'dev.<base64url(json)>' — bloqueado em produção."""

    async def verify(self, token: str) -> AuthUser:
        if not token.startswith("dev."):
            raise UnauthorizedError("Token de desenvolvimento inválido.")
        raw = token[4:]
        try:
            padded = raw + "=" * (-len(raw) % 4)
            payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        except Exception as exc:
            raise UnauthorizedError("Token de desenvolvimento inválido.") from exc
        uid = str(payload.get("uid") or "").strip()
        if not uid:
            raise UnauthorizedError("Token de desenvolvimento sem uid.")
        return AuthUser(
            uid=uid,
            email=payload.get("email"),
            name=payload.get("name"),
            picture=payload.get("picture"),
            provider="dev",
        )


class FirebaseTokenVerifier:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def verify(self, token: str) -> AuthUser:
        ensure_firebase_app(self._settings)
        from firebase_admin import auth as firebase_auth

        try:
            decoded = await asyncio.to_thread(
                firebase_auth.verify_id_token, token, check_revoked=False
            )
        except Exception as exc:
            raise UnauthorizedError("Token de autenticação inválido ou expirado.") from exc
        return AuthUser(
            uid=decoded["uid"],
            email=decoded.get("email"),
            name=decoded.get("name"),
            picture=decoded.get("picture"),
            provider="firebase",
        )


def build_verifier(settings: Settings) -> AuthVerifier:
    if settings.auth_mode == "dev":
        return DevTokenVerifier()
    return FirebaseTokenVerifier(settings)
