from __future__ import annotations

from typing import Any

from app.content.languages import CEFR_LEVELS, LANGUAGE_NAMES, LANGUAGES
from app.content.placement import PLACEMENT_TESTS, score_placement
from app.context import AppContext
from app.core.auth import AuthUser
from app.core.errors import BadRequestError, NotFoundError
from app.core.ids import pair_id
from app.core.time import to_iso
from app.modules.gamification.service import (
    empty_counters,
    serialize_user,
    sync_leaderboard,
)


def _default_name(auth: AuthUser) -> str:
    if auth.name:
        return auth.name.strip()[:60]
    if auth.email:
        local = auth.email.split("@")[0].replace(".", " ").replace("_", " ").strip()
        if local:
            return local.title()[:60]
    return "Estudante"


async def ensure_user(ctx: AppContext, auth: AuthUser) -> dict[str, Any]:
    existing = await ctx.store.get("users", auth.uid)
    now = ctx.now()
    if existing:
        changed = False
        if auth.email and existing.get("email") != auth.email:
            existing["email"] = auth.email
            changed = True
        if auth.picture and existing.get("photoURL") != auth.picture:
            existing["photoURL"] = auth.picture
            changed = True
        if not existing.get("name"):
            existing["name"] = _default_name(auth)
            changed = True
        if changed:
            existing["updatedAt"] = to_iso(now)
            await ctx.store.set("users", auth.uid, {k: v for k, v in existing.items() if k != "id"})
        return existing

    settings = ctx.settings
    week = ctx.current_week()
    month = ctx.current_month()
    today = ctx.today()
    user: dict[str, Any] = {
        "name": _default_name(auth),
        "email": auth.email or "",
        "photoURL": auth.picture,
        "createdAt": to_iso(now),
        "updatedAt": to_iso(now),
        "totalXP": 0,
        "currentStreak": 0,
        "longestStreak": 0,
        "lastActivityDate": None,
        "dailyGoalXP": settings.default_daily_goal,
        "activeLanguageId": None,
        "currentLevel": None,
        "onboardingCompleted": False,
        "weekKey": week,
        "weeklyXP": 0,
        "monthKey": month,
        "monthlyXP": 0,
        "dailyXPDate": today,
        "dailyXP": 0,
        "dailyGoalAwardedDate": None,
        "lastReviewXpDate": None,
        "counters": empty_counters(week),
        "weeklyAwards": {},
        "lessonsCompleted": 0,
        "conversationsCompleted": 0,
        "flashcardsReviewed": 0,
        "exercisesAnswered": 0,
        "aiChatsCount": 0,
    }
    await ctx.store.set("users", auth.uid, user)
    return {**user, "id": auth.uid}


def language_by_id(language_id: str) -> dict | None:
    for language in LANGUAGES:
        if language["id"] == language_id:
            return language
    return None


def _public_language(language: dict) -> dict:
    return {
        "id": language["id"],
        "name": language["name"],
        "nativeName": language.get("nativeName"),
        "code": language["code"],
        "flag": language.get("flag"),
        "enabled": language.get("enabled", True),
    }


async def list_languages(ctx: AppContext) -> list[dict]:
    docs = await ctx.store.query("languages", where=[("enabled", "==", True)])
    if not docs:
        docs = LANGUAGES
    order = {item["id"]: index for index, item in enumerate(LANGUAGES)}
    docs.sort(key=lambda item: order.get(item.get("id", ""), 999))
    return [_public_language(item) for item in docs]


async def list_enrollments(ctx: AppContext, user_id: str) -> list[dict]:
    enrollments = await ctx.store.query("userLanguages", where=[("userId", "==", user_id)])
    enrollments.sort(key=lambda item: item.get("startedAt") or "")
    result = []
    for enrollment in enrollments:
        language = language_by_id(enrollment.get("languageId", "")) or {}
        result.append(
            {
                "languageId": enrollment.get("languageId"),
                "languageName": language.get("name", enrollment.get("languageId")),
                "flag": language.get("flag"),
                "currentLevel": enrollment.get("currentLevel"),
                "targetLevel": enrollment.get("targetLevel"),
                "startedAt": enrollment.get("startedAt"),
                "status": enrollment.get("status", "active"),
            }
        )
    return result


async def get_me(ctx: AppContext, user: dict[str, Any]) -> dict[str, Any]:
    active_language = None
    if user.get("activeLanguageId"):
        language = language_by_id(user["activeLanguageId"])
        if language:
            active_language = _public_language(language)
    serialized = serialize_user(ctx, user)
    return {
        **serialized,
        "activeLanguage": active_language,
        "languages": await list_enrollments(ctx, user["id"]),
        "ai": {
            "provider": ctx.ai.provider_name,
            "demoMode": ctx.ai.is_stub,
            "dailyLimit": ctx.settings.ai_daily_limit,
            "remainingToday": await ctx.ai.remaining_quota(user["id"]),
        },
        "config": {
            "xp": {
                "exercise": ctx.settings.xp_exercise,
                "lesson": ctx.settings.xp_lesson,
                "review": ctx.settings.xp_review,
                "dailyGoal": ctx.settings.xp_daily_goal,
                "weeklyChallenge": ctx.settings.xp_weekly_challenge,
                "conversation": ctx.settings.xp_conversation,
                "reading": ctx.settings.xp_reading,
                "listening": ctx.settings.xp_listening,
                "writing": ctx.settings.xp_writing,
            },
            "cefrLevels": CEFR_LEVELS,
        },
    }


async def update_me(ctx: AppContext, user: dict[str, Any], data: dict[str, Any]) -> dict[str, Any]:
    changed = False
    if "name" in data and data["name"] is not None:
        user["name"] = data["name"].strip()
        changed = True
    if "dailyGoalXP" in data and data["dailyGoalXP"] is not None:
        user["dailyGoalXP"] = int(data["dailyGoalXP"])
        changed = True
    if "photoURL" in data:
        user["photoURL"] = data["photoURL"]
        changed = True
    if changed:
        user["updatedAt"] = ctx.now_iso()
        await ctx.store.set("users", user["id"], {k: v for k, v in user.items() if k != "id"})
        await sync_leaderboard(ctx, user)
    return await get_me(ctx, user)


async def enroll_language(
    ctx: AppContext, user: dict[str, Any], language_id: str, level: str, target_level: str | None
) -> dict[str, Any]:
    language = language_by_id(language_id)
    doc = await ctx.store.get("languages", language_id)
    if doc:
        language = doc
    if not language or not language.get("enabled", True):
        raise NotFoundError("Idioma não encontrado ou não está habilitado.")
    if level not in CEFR_LEVELS:
        raise BadRequestError("Nível inválido. Use um nível CEFR (A1 a C2).")
    target = target_level or level
    if target not in CEFR_LEVELS:
        raise BadRequestError("Nível-alvo inválido.")
    now = ctx.now_iso()
    enrollment_id = pair_id(user["id"], language_id)
    existing = await ctx.store.get("userLanguages", enrollment_id)
    enrollment = {
        "userId": user["id"],
        "languageId": language_id,
        "currentLevel": level,
        "targetLevel": target,
        "startedAt": existing.get("startedAt") if existing else now,
        "updatedAt": now,
        "status": "active",
    }
    await ctx.store.set("userLanguages", enrollment_id, enrollment)
    user["activeLanguageId"] = language_id
    user["currentLevel"] = level
    user["onboardingCompleted"] = True
    user["updatedAt"] = now
    await ctx.store.set("users", user["id"], {k: v for k, v in user.items() if k != "id"})
    await sync_leaderboard(ctx, user)
    return {
        "user": await get_me(ctx, user),
        "enrollment": enrollment,
    }


async def set_active_language(
    ctx: AppContext, user: dict[str, Any], language_id: str
) -> dict[str, Any]:
    enrollment = await ctx.store.get("userLanguages", pair_id(user["id"], language_id))
    if not enrollment:
        raise BadRequestError("Você ainda não estuda esse idioma. Faça a matrícula primeiro.")
    now = ctx.now_iso()
    user["activeLanguageId"] = language_id
    user["currentLevel"] = enrollment.get("currentLevel")
    user["onboardingCompleted"] = True
    user["updatedAt"] = now
    await ctx.store.set("users", user["id"], {k: v for k, v in user.items() if k != "id"})
    await sync_leaderboard(ctx, user)
    return await get_me(ctx, user)


async def update_level(
    ctx: AppContext, user: dict[str, Any], language_id: str, level: str, target_level: str | None = None
) -> dict[str, Any]:
    if level not in CEFR_LEVELS:
        raise BadRequestError("Nível inválido.")
    enrollment_id = pair_id(user["id"], language_id)
    enrollment = await ctx.store.get("userLanguages", enrollment_id)
    if not enrollment:
        raise NotFoundError("Matrícula não encontrada para este idioma.")
    enrollment["currentLevel"] = level
    if target_level:
        if target_level not in CEFR_LEVELS:
            raise BadRequestError("Nível-alvo inválido.")
        enrollment["targetLevel"] = target_level
    enrollment["updatedAt"] = ctx.now_iso()
    await ctx.store.set("userLanguages", enrollment_id, enrollment)
    if user.get("activeLanguageId") == language_id:
        user["currentLevel"] = level
        user["updatedAt"] = ctx.now_iso()
        await ctx.store.set("users", user["id"], {k: v for k, v in user.items() if k != "id"})
        await sync_leaderboard(ctx, user)
    return await get_me(ctx, user)


def get_placement_test(language_id: str) -> dict[str, Any]:
    test = PLACEMENT_TESTS.get(language_id)
    if not test:
        return {"available": False, "languageId": language_id, "questions": []}
    return {
        "available": True,
        "languageId": language_id,
        "title": test["title"],
        "description": test["description"],
        "questions": [
            {"id": q["id"], "question": q["question"], "options": q["options"]}
            for q in test["questions"]
        ],
    }


def submit_placement(language_id: str, answers: dict[str, str]) -> dict[str, Any]:
    if language_id not in PLACEMENT_TESTS:
        raise NotFoundError("Teste de nivelamento não disponível para este idioma.")
    test = PLACEMENT_TESTS[language_id]
    valid_ids = {q["id"] for q in test["questions"]}
    filtered = {
        key: value for key, value in answers.items() if key in valid_ids and isinstance(value, str)
    }
    if not filtered:
        raise BadRequestError("Envie ao menos uma resposta para o teste de nivelamento.")
    result = score_placement(filtered)
    result["languageName"] = LANGUAGE_NAMES.get(language_id, language_id)
    result["answered"] = len(filtered)
    return result
