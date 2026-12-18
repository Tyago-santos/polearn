from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from fastapi import Request

from app.ai.service import AiService
from app.config import Settings
from app.core.auth import AuthVerifier, build_verifier
from app.core.time import date_key, month_key, to_iso, utcnow, week_key
from app.store.base import Store


@dataclass
class AppContext:
    settings: Settings
    store: Store
    auth: AuthVerifier
    ai: AiService
    clock: Callable[[], datetime] = field(default=utcnow)

    def now(self) -> datetime:
        return self.clock()

    def now_iso(self) -> str:
        return to_iso(self.now())

    def today(self) -> str:
        return date_key(self.now(), self.settings.timezone)

    def current_week(self) -> str:
        return week_key(self.now(), self.settings.timezone)

    def current_month(self) -> str:
        return month_key(self.now(), self.settings.timezone)


def get_ctx(request: Request) -> AppContext:
    return request.app.state.ctx


def build_context(settings: Settings, store: Store, ai: AiService | None = None) -> AppContext:
    auth = build_verifier(settings)
    service = ai or AiService.build(settings, store)
    return AppContext(settings=settings, store=store, auth=auth, ai=service)
