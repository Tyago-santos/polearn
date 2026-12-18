from __future__ import annotations

import re
from typing import Any

from app.content.languages import CEFR_LEVELS, LANGUAGE_NAMES
from app.context import AppContext
from app.core.errors import BadRequestError, NotFoundError
from app.core.ids import new_id
from app.modules.gamification.service import level_info, record_activity
from app.modules.progress.service import record_results
from app.modules.users.service import language_by_id

TOPIC = "Escrita"


def _word_count(text: str) -> int:
    return len(re.findall(r"[\wÀ-ÿ'-]+", text, flags=re.UNICODE))


def _public_prompt(doc: dict[str, Any], progress: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "id": doc["id"],
        "languageId": doc.get("languageId"),
        "level": doc.get("level"),
        "title": doc.get("title"),
        "type": doc.get("type"),
        "description": doc.get("description"),
        "instructions": doc.get("instructions"),
        "prompt": doc.get("prompt"),
        "minWords": int(doc.get("minWords", 20)),
        "maxWords": int(doc.get("maxWords", 150)),
        "topic": doc.get("topic") or TOPIC,
        "estimatedMinutes": doc.get("estimatedMinutes", 10),
        "tips": doc.get("tips") or [],
        "completed": bool((progress or {}).get("completed")),
        "bestScore": (progress or {}).get("bestScore"),
        "attempts": int((progress or {}).get("attempts", 0)),
    }


async def list_prompts(
    ctx: AppContext,
    user: dict[str, Any],
    *,
    language_id: str | None = None,
    level: str | None = None,
) -> dict[str, Any]:
    lang_id = language_id or user.get("activeLanguageId")
    if not lang_id:
        raise BadRequestError("Selecione um idioma para continuar.", code="language_not_selected")
    docs = await ctx.store.query("writingPrompts", where=[("languageId", "==", lang_id)])
    all_docs = docs
    if level:
        docs = [doc for doc in docs if doc.get("level") == level]
    order = {"A1": 0, "A2": 1, "B1": 2, "B2": 3, "C1": 4, "C2": 5}
    docs.sort(key=lambda doc: (order.get(doc.get("level", ""), 9), doc.get("title", "")))
    submissions = await ctx.store.query("writingSubmissions", where=[("userId", "==", user["id"])])
    by_prompt: dict[str, dict[str, Any]] = {}
    for sub in submissions:
        if sub.get("languageId") != lang_id:
            continue
        prompt_id = sub.get("promptId")
        entry = by_prompt.setdefault(prompt_id, {"completed": True, "bestScore": 0, "attempts": 0})
        entry["attempts"] += 1
        entry["bestScore"] = max(int(entry["bestScore"]), int(sub.get("overallScore", 0)))
    available_levels = sorted(
        {doc.get("level") for doc in all_docs if doc.get("level")},
        key=lambda lv: CEFR_LEVELS.index(lv) if lv in CEFR_LEVELS else 9,
    )
    language = language_by_id(lang_id) or {}
    return {
        "language": {"id": lang_id, "name": LANGUAGE_NAMES.get(lang_id, language.get("name")), "flag": language.get("flag")},
        "level": level,
        "availableLevels": available_levels,
        "prompts": [_public_prompt(doc, by_prompt.get(doc["id"])) for doc in docs],
        "xpForSubmission": ctx.settings.xp_writing,
    }


async def get_prompt(ctx: AppContext, user: dict[str, Any], prompt_id: str) -> dict[str, Any]:
    doc = await ctx.store.get("writingPrompts", prompt_id)
    if not doc:
        raise NotFoundError("Proposta de redação não encontrada.")
    submissions = await ctx.store.query("writingSubmissions", where=[("userId", "==", user["id"])])
    related = [sub for sub in submissions if sub.get("promptId") == prompt_id]
    related.sort(key=lambda sub: sub.get("createdAt") or "", reverse=True)
    best_score = max((int(sub.get("overallScore", 0)) for sub in related), default=None)
    progress = (
        {"completed": bool(related), "bestScore": best_score, "attempts": len(related)}
        if related
        else None
    )
    latest = related[0] if related else None
    return {
        "prompt": _public_prompt(doc, progress),
        "latestSubmission": (
            {
                "id": latest["id"],
                "content": latest.get("content"),
                "evaluation": latest.get("evaluation"),
                "overallScore": latest.get("overallScore"),
                "wordCount": latest.get("wordCount"),
                "createdAt": latest.get("createdAt"),
            }
            if latest
            else None
        ),
        "submissionsCount": len(related),
        "xpForSubmission": ctx.settings.xp_writing,
    }


async def submit_writing(
    ctx: AppContext, user: dict[str, Any], prompt_id: str, content: str
) -> dict[str, Any]:
    clean = content.strip()
    if len(clean) < 10:
        raise BadRequestError("Escreva um texto um pouco maior antes de enviar (mínimo de 10 caracteres).")
    if len(clean) > 5000:
        raise BadRequestError("Texto muito longo. Use até 5000 caracteres.")
    prompt = await ctx.store.get("writingPrompts", prompt_id)
    if not prompt:
        raise NotFoundError("Proposta de redação não encontrada.")
    language_id = prompt.get("languageId") or user.get("activeLanguageId")
    if not language_id:
        raise BadRequestError("Proposta sem idioma associado.")
    language = language_by_id(language_id) or {}
    level = prompt.get("level") or user.get("currentLevel") or "A1"
    prompt_text = (
        f"{prompt.get('title')}\n{prompt.get('instructions') or ''}\n{prompt.get('prompt') or ''}"
    )
    evaluation = await ctx.ai.evaluate_writing(
        user["id"],
        prompt_text=prompt_text,
        level=level,
        language_name=LANGUAGE_NAMES.get(language_id, language.get("name", language_id)),
        content=clean,
    )
    evaluation_data = evaluation.model_dump()
    words = _word_count(clean)
    min_words = int(prompt.get("minWords", 20))
    max_words = int(prompt.get("maxWords", 150))
    evaluation_data["wordCount"] = words
    evaluation_data["meetsMinWords"] = words >= min_words
    evaluation_data["meetsMaxWords"] = words <= max_words

    progress_result = await record_results(
        ctx,
        user["id"],
        language_id,
        [{"topic": TOPIC, "isCorrect": evaluation.overallScore >= 60}],
    )
    now = ctx.now_iso()
    activity = await record_activity(
        ctx,
        user,
        base_xp=ctx.settings.xp_writing,
        language_id=language_id,
    )
    submission_id = new_id()
    submission = {
        "userId": user["id"],
        "promptId": prompt_id,
        "languageId": language_id,
        "title": prompt.get("title"),
        "level": level,
        "content": clean,
        "wordCount": words,
        "evaluation": evaluation_data,
        "overallScore": evaluation.overallScore,
        "earnedXP": activity["xpEarned"],
        "createdAt": now,
    }
    await ctx.store.set("writingSubmissions", submission_id, submission)
    session_id = new_id()
    passed = evaluation.overallScore >= 60
    session = {
        "userId": user["id"],
        "languageId": language_id,
        "activityType": "writing",
        "lessonId": None,
        "writingPromptId": prompt_id,
        "title": f"Redação: {prompt.get('title')}",
        "topic": TOPIC,
        "status": "completed",
        "startedAt": now,
        "completedAt": ctx.now_iso(),
        "totalQuestions": 1,
        "correctAnswers": 1 if passed else 0,
        "incorrectAnswers": 0 if passed else 1,
        "scorePercent": evaluation.overallScore,
        "earnedXP": activity["xpEarned"],
        "baseXP": ctx.settings.xp_writing,
    }
    await ctx.store.set("studySessions", session_id, session)
    return {
        "submission": {
            "id": submission_id,
            **{k: v for k, v in submission.items() if k != "userId"},
        },
        "xp": activity,
        "level": level_info(activity["totalXP"]),
        "masteryChanges": progress_result["changes"],
        "remainingToday": await ctx.ai.remaining_quota(user["id"]),
    }


async def list_submissions(
    ctx: AppContext,
    user: dict[str, Any],
    *,
    prompt_id: str | None = None,
    language_id: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    docs = await ctx.store.query("writingSubmissions", where=[("userId", "==", user["id"])])
    if prompt_id:
        docs = [doc for doc in docs if doc.get("promptId") == prompt_id]
    if language_id:
        docs = [doc for doc in docs if doc.get("languageId") == language_id]
    docs.sort(key=lambda doc: doc.get("createdAt") or "", reverse=True)
    return [
        {
            "id": doc["id"],
            "promptId": doc.get("promptId"),
            "languageId": doc.get("languageId"),
            "title": doc.get("title"),
            "level": doc.get("level"),
            "content": doc.get("content"),
            "wordCount": doc.get("wordCount"),
            "overallScore": doc.get("overallScore"),
            "earnedXP": doc.get("earnedXP", 0),
            "evaluation": doc.get("evaluation"),
            "createdAt": doc.get("createdAt"),
        }
        for doc in docs[:limit]
    ]
