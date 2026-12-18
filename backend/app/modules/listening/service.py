from __future__ import annotations

from typing import Any

from app.content.languages import CEFR_LEVELS, LANGUAGE_NAMES
from app.context import AppContext
from app.core.answers import check_answer
from app.core.errors import BadRequestError, NotFoundError
from app.core.ids import new_id, pair_id
from app.modules.gamification.service import level_info, record_activity
from app.modules.progress.service import record_results
from app.modules.users.service import language_by_id

TOPIC = "Compreensão auditiva"


def _public_question(question: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": question["id"],
        "question": question["question"],
        "options": question.get("options") or [],
    }


def _metadata(doc: dict[str, Any], progress: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "id": doc["id"],
        "languageId": doc.get("languageId"),
        "level": doc.get("level"),
        "title": doc.get("title"),
        "description": doc.get("description"),
        "topic": doc.get("topic") or TOPIC,
        "durationSeconds": doc.get("durationSeconds", 40),
        "accent": doc.get("accent"),
        "hasAudio": bool(doc.get("audioUrl")),
        "audioUrl": doc.get("audioUrl"),
        "questionCount": len(doc.get("questions") or []),
        "completed": bool((progress or {}).get("completed")),
        "bestScore": (progress or {}).get("bestScore"),
        "attempts": int((progress or {}).get("attempts", 0)),
    }


async def list_items(
    ctx: AppContext,
    user: dict[str, Any],
    *,
    language_id: str | None = None,
    level: str | None = None,
) -> dict[str, Any]:
    lang_id = language_id or user.get("activeLanguageId")
    if not lang_id:
        raise BadRequestError("Selecione um idioma para continuar.", code="language_not_selected")
    docs = await ctx.store.query("listeningItems", where=[("languageId", "==", lang_id)])
    all_docs = docs
    if level:
        docs = [doc for doc in docs if doc.get("level") == level]
    order = {"A1": 0, "A2": 1, "B1": 2, "B2": 3, "C1": 4, "C2": 5}
    docs.sort(key=lambda doc: (order.get(doc.get("level", ""), 9), doc.get("title", "")))
    progress_docs = await ctx.store.query("listeningProgress", where=[("userId", "==", user["id"])])
    progress_map = {doc["itemId"]: doc for doc in progress_docs if doc.get("languageId") == lang_id}
    available_levels = sorted({doc.get("level") for doc in all_docs if doc.get("level")}, key=lambda lv: CEFR_LEVELS.index(lv) if lv in CEFR_LEVELS else 9)
    language = language_by_id(lang_id) or {}
    return {
        "language": {"id": lang_id, "name": LANGUAGE_NAMES.get(lang_id, language.get("name")), "flag": language.get("flag")},
        "level": level,
        "availableLevels": available_levels,
        "items": [_metadata(doc, progress_map.get(doc["id"])) for doc in docs],
    }


async def get_item(ctx: AppContext, user: dict[str, Any], item_id: str) -> dict[str, Any]:
    doc = await ctx.store.get("listeningItems", item_id)
    if not doc:
        raise NotFoundError("Áudio de compreensão auditiva não encontrado.")
    progress = await ctx.store.get("listeningProgress", pair_id(user["id"], item_id))
    return {
        "item": {
            **_metadata(doc, progress),
            "transcript": doc.get("transcript") or "",
        },
        "questions": [_public_question(q) for q in (doc.get("questions") or [])],
        "progress": {
            "completed": bool((progress or {}).get("completed")),
            "bestScore": (progress or {}).get("bestScore"),
            "attempts": int((progress or {}).get("attempts", 0)),
        },
        "xp": {"perCorrect": ctx.settings.xp_exercise, "completionBonus": ctx.settings.xp_listening},
    }


async def submit_item(
    ctx: AppContext,
    user: dict[str, Any],
    item_id: str,
    answers: dict[str, Any],
) -> dict[str, Any]:
    doc = await ctx.store.get("listeningItems", item_id)
    if not doc:
        raise NotFoundError("Áudio de compreensão auditiva não encontrado.")
    questions = doc.get("questions") or []
    if not questions:
        raise BadRequestError("Este áudio não possui perguntas.")
    answered = {str(k): v for k, v in answers.items() if v is not None and str(v).strip() != ""}
    if not answered:
        raise BadRequestError("Responda ao menos uma pergunta antes de enviar.")
    language_id = doc.get("languageId") or user.get("activeLanguageId")
    if not language_id:
        raise BadRequestError("Item sem idioma associado.")
    now = ctx.now_iso()
    corrections: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    correct_count = 0
    for question in questions:
        given = answered.get(question["id"])
        is_correct = check_answer(
            {
                "type": "multiple_choice",
                "options": question.get("options") or [],
                "correctAnswer": question["correctAnswer"],
            },
            given,
        ) if given is not None else False
        if is_correct:
            correct_count += 1
        results.append({"topic": TOPIC, "isCorrect": is_correct})
        await ctx.store.set(
            "userAnswers",
            new_id(),
            {
                "userId": user["id"],
                "exerciseId": f"{item_id}:{question['id']}",
                "lessonId": None,
                "sessionId": None,
                "languageId": language_id,
                "answer": given,
                "isCorrect": is_correct,
                "topic": TOPIC,
                "question": question["question"],
                "correctAnswer": question["correctAnswer"],
                "explanation": question.get("explanation"),
                "answeredAt": now,
            },
        )
        corrections.append(
            {
                "questionId": question["id"],
                "question": question["question"],
                "isCorrect": is_correct,
                "userAnswer": given,
                "correctAnswer": question["correctAnswer"],
                "explanation": question.get("explanation"),
            }
        )
    total = len(questions)
    score_percent = round(correct_count / total * 100) if total else 0
    progress_result = await record_results(ctx, user["id"], language_id, results)

    progress_id = pair_id(user["id"], item_id)
    existing = await ctx.store.get("listeningProgress", progress_id)
    listening_progress = {
        "userId": user["id"],
        "itemId": item_id,
        "languageId": language_id,
        "completed": True,
        "bestScore": max(int((existing or {}).get("bestScore", 0)), score_percent),
        "lastScore": score_percent,
        "attempts": int((existing or {}).get("attempts", 0)) + 1,
        "completedAt": now,
        "lastListenedAt": now,
    }
    await ctx.store.set("listeningProgress", progress_id, listening_progress)

    base_xp = correct_count * ctx.settings.xp_exercise + ctx.settings.xp_listening
    activity = await record_activity(
        ctx,
        user,
        base_xp=base_xp,
        counters={"exercises": total},
        language_id=language_id,
    )
    session_id = new_id()
    session = {
        "userId": user["id"],
        "languageId": language_id,
        "activityType": "listening",
        "lessonId": None,
        "listeningId": item_id,
        "title": doc.get("title"),
        "topic": TOPIC,
        "status": "completed",
        "startedAt": now,
        "completedAt": ctx.now_iso(),
        "totalQuestions": total,
        "correctAnswers": correct_count,
        "incorrectAnswers": total - correct_count,
        "scorePercent": score_percent,
        "earnedXP": activity["xpEarned"],
        "baseXP": base_xp,
    }
    await ctx.store.set("studySessions", session_id, session)
    return {
        "itemId": item_id,
        "title": doc.get("title"),
        "total": total,
        "correct": correct_count,
        "incorrect": total - correct_count,
        "scorePercent": score_percent,
        "corrections": corrections,
        "xp": activity,
        "level": level_info(activity["totalXP"]),
        "masteryChanges": progress_result["changes"],
        "progress": listening_progress,
    }
