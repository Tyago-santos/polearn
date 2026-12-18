from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.ai.service import AiService
from app.config import Settings
from app.content.seed import seed_all
from app.context import AppContext, build_context
from app.core.errors import AppError
from app.core.time import to_iso, utcnow
from app.modules.conversation.router import router as conversation_router
from app.modules.exercises.router import router as exercises_router
from app.modules.gamification.router import ranking_router
from app.modules.gamification.router import router as gamification_router
from app.modules.learning.router import lessons_router, sessions_router
from app.modules.listening.router import router as listening_router
from app.modules.progress.router import router as progress_router
from app.modules.reading.router import router as reading_router
from app.modules.recommendations.router import router as recommendations_router
from app.modules.teacher.router import router as teacher_router
from app.modules.users.router import router as users_router
from app.modules.vocabulary.router import router as vocabulary_router
from app.modules.writing.router import router as writing_router
from app.store.base import Store
from app.store.firestore import FirestoreStore
from app.store.memory import MemoryStore

logger = logging.getLogger("polearn")


def create_app(
    settings: Settings | None = None,
    *,
    store: Store | None = None,
    ai: AiService | None = None,
) -> FastAPI:
    settings = settings or Settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if store is None:
        store = FirestoreStore(settings) if settings.data_backend == "firestore" else MemoryStore()
    ctx = build_context(settings, store, ai)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        current_ctx: AppContext = app.state.ctx
        if current_ctx.settings.seed_on_start:
            counts = await seed_all(current_ctx.store)
            logger.info("Conteúdo base carregado: %s", counts)
        if current_ctx.ai.is_stub:
            logger.warning(
                "IA em modo demonstração (stub). Configure GEMINI_API_KEY para respostas reais."
            )
        yield

    app = FastAPI(
        title=settings.app_name,
        description=(
            "API do PoLearn: plataforma gamificada de aprendizagem de idiomas com IA, "
            "aprendizagem adaptativa e ranking validado no servidor."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.ctx = ctx

    origins = settings.cors_origin_list
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=origins != ["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        _ = request
        if exc.status_code >= 500:
            logger.error("AppError %s: %s (%s)", exc.code, exc.message, exc.details)
        return JSONResponse(status_code=exc.status_code, content=exc.to_payload())

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        _ = request
        details = [
            {
                "field": ".".join(str(part) for part in error.get("loc", [])),
                "message": str(error.get("msg", "Valor inválido")),
                "type": str(error.get("type", "value_error")),
            }
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Dados inválidos na requisição.",
                    "details": details,
                }
            },
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        _ = request
        codes = {404: "not_found", 405: "method_not_allowed", 401: "unauthorized", 403: "forbidden"}
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": codes.get(exc.status_code, "http_error"),
                    "message": str(exc.detail) if exc.detail else "Erro na requisição.",
                }
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Erro não tratado em %s %s", request.method, request.url.path)
        _ = exc
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "Erro interno inesperado. Tente novamente em instantes.",
                }
            },
        )

    @app.get("/", tags=["health"])
    async def root() -> dict[str, Any]:
        return {
            "name": settings.app_name,
            "version": "1.0.0",
            "docs": "/docs",
            "health": "/api/health",
        }

    @app.get("/api/health", tags=["health"])
    @app.get("/health", include_in_schema=False)
    async def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "env": settings.app_env,
            "dataBackend": settings.data_backend,
            "authMode": settings.auth_mode,
            "aiProvider": ctx.ai.provider_name,
            "time": to_iso(utcnow()),
        }

    for router in (
        users_router,
        lessons_router,
        sessions_router,
        exercises_router,
        vocabulary_router,
        progress_router,
        gamification_router,
        ranking_router,
        recommendations_router,
        teacher_router,
        conversation_router,
        reading_router,
        listening_router,
        writing_router,
    ):
        app.include_router(router)

    return app


app = create_app()
