from __future__ import annotations

from datetime import timedelta
from typing import Any

from app.content.languages import LANGUAGE_NAMES
from app.context import AppContext
from app.core.ids import pair_id
from app.core.time import date_key, parse_iso
from app.modules.gamification.service import level_info, weekly_challenges_progress
from app.modules.users.service import language_by_id


def progress_doc_id(user_id: str, language_id: str) -> str:
    return pair_id(user_id, language_id)


def _empty_progress(user_id: str, language_id: str) -> dict[str, Any]:
    return {
        "id": progress_doc_id(user_id, language_id),
        "userId": user_id,
        "languageId": language_id,
        "topics": {},
        "totalAnswers": 0,
        "correctAnswers": 0,
        "updatedAt": None,
    }


async def get_progress_doc(ctx: AppContext, user_id: str, language_id: str) -> dict[str, Any]:
    doc = await ctx.store.get("userProgress", progress_doc_id(user_id, language_id))
    return doc or _empty_progress(user_id, language_id)


def _update_mastery_entry(entry: dict[str, Any], is_correct: bool, now: str) -> None:
    mastery = float(entry.get("mastery", 0.5))
    if int(entry.get("attempts", 0)) == 0:
        mastery = 0.5
    if is_correct:
        mastery = mastery + (1.0 - mastery) * 0.2
        entry["correct"] = int(entry.get("correct", 0)) + 1
    else:
        mastery = mastery * 0.75
        entry["incorrect"] = int(entry.get("incorrect", 0)) + 1
    entry["mastery"] = round(max(0.0, min(1.0, mastery)), 4)
    entry["attempts"] = int(entry.get("attempts", 0)) + 1
    entry["lastUpdated"] = now


async def record_results(
    ctx: AppContext,
    user_id: str,
    language_id: str,
    results: list[dict[str, Any]],
) -> dict[str, Any]:
    """Atualiza o domínio por assunto. `results`: [{'topic': str, 'isCorrect': bool}]"""
    if not results:
        return {"changes": [], "progress": await get_progress_doc(ctx, user_id, language_id)}
    progress = await get_progress_doc(ctx, user_id, language_id)
    topics: dict[str, Any] = progress.get("topics") or {}
    now = ctx.now_iso()
    changes_by_topic: dict[str, dict[str, Any]] = {}
    for result in results:
        topic = str(result.get("topic") or "Geral").strip() or "Geral"
        is_correct = bool(result.get("isCorrect"))
        entry = topics.get(topic) or {
            "mastery": 0.5,
            "attempts": 0,
            "correct": 0,
            "incorrect": 0,
            "lastUpdated": now,
        }
        if topic in changes_by_topic:
            change = changes_by_topic[topic]
        else:
            change = {
                "topic": topic,
                "before": round(float(entry.get("mastery", 0.5)) * 100),
                "answers": 0,
                "correct": 0,
                "incorrect": 0,
            }
            changes_by_topic[topic] = change
        _update_mastery_entry(entry, is_correct, now)
        topics[topic] = entry
        change["after"] = round(float(entry["mastery"]) * 100)
        change["delta"] = change["after"] - change["before"]
        change["answers"] += 1
        if is_correct:
            change["correct"] += 1
        else:
            change["incorrect"] += 1
        change["isCorrect"] = change["incorrect"] == 0
        progress["totalAnswers"] = int(progress.get("totalAnswers", 0)) + 1
        if is_correct:
            progress["correctAnswers"] = int(progress.get("correctAnswers", 0)) + 1
    progress["topics"] = topics
    progress["updatedAt"] = now
    payload = {k: v for k, v in progress.items() if k != "id"}
    await ctx.store.set("userProgress", progress["id"], payload)
    return {"changes": list(changes_by_topic.values()), "progress": progress}


def serialize_topics(progress: dict[str, Any]) -> list[dict[str, Any]]:
    topics: dict[str, Any] = progress.get("topics") or {}
    result: list[dict[str, Any]] = []
    for topic, entry in topics.items():
        attempts = int(entry.get("attempts", 0))
        correct = int(entry.get("correct", 0))
        result.append(
            {
                "topic": topic,
                "mastery": float(entry.get("mastery", 0.0)),
                "masteryPercent": round(float(entry.get("mastery", 0.0)) * 100),
                "attempts": attempts,
                "correct": correct,
                "incorrect": int(entry.get("incorrect", 0)),
                "accuracyPercent": round(correct / attempts * 100) if attempts else 0,
                "lastUpdated": entry.get("lastUpdated"),
            }
        )
    result.sort(key=lambda item: (item["mastery"], -item["attempts"], item["topic"]))
    return result


def weak_topics(progress: dict[str, Any], *, min_attempts: int = 2, threshold: float = 0.65) -> list[dict[str, Any]]:
    return [
        topic
        for topic in serialize_topics(progress)
        if topic["attempts"] >= min_attempts and topic["mastery"] < threshold
    ]


def recurring_errors(progress: dict[str, Any], *, min_errors: int = 2) -> list[dict[str, Any]]:
    topics: dict[str, Any] = progress.get("topics") or {}
    errors: list[dict[str, Any]] = []
    for topic, entry in topics.items():
        incorrect = int(entry.get("incorrect", 0))
        attempts = int(entry.get("attempts", 0))
        if incorrect >= min_errors and attempts and incorrect / attempts >= 0.4:
            errors.append(
                {
                    "topic": topic,
                    "incorrect": incorrect,
                    "attempts": attempts,
                    "masteryPercent": round(float(entry.get("mastery", 0.0)) * 100),
                }
            )
    errors.sort(key=lambda item: (-item["incorrect"], item["masteryPercent"]))
    return errors


def serialize_session(session: dict[str, Any]) -> dict[str, Any]:
    total = int(session.get("totalQuestions", 0))
    correct = int(session.get("correctAnswers", 0))
    return {
        "id": session["id"],
        "activityType": session.get("activityType"),
        "languageId": session.get("languageId"),
        "lessonId": session.get("lessonId"),
        "title": session.get("title") or "Sessão de estudo",
        "topic": session.get("topic"),
        "status": session.get("status", "completed"),
        "startedAt": session.get("startedAt"),
        "completedAt": session.get("completedAt"),
        "totalQuestions": total,
        "correctAnswers": correct,
        "incorrectAnswers": int(session.get("incorrectAnswers", 0)),
        "earnedXP": int(session.get("earnedXP", 0)),
        "scorePercent": (
            int(session["scorePercent"])
            if session.get("scorePercent") is not None
            else (round(correct / total * 100) if total else 0)
        ),
    }


async def recent_sessions(
    ctx: AppContext,
    user_id: str,
    *,
    language_id: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    docs = await ctx.store.query("studySessions", where=[("userId", "==", user_id)])
    if language_id:
        docs = [doc for doc in docs if doc.get("languageId") == language_id]
    docs.sort(key=lambda doc: doc.get("startedAt") or "", reverse=True)
    return docs[:limit]


async def session_history(
    ctx: AppContext,
    user_id: str,
    *,
    language_id: str | None = None,
    activity_type: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> dict[str, Any]:
    docs = await ctx.store.query("studySessions", where=[("userId", "==", user_id)])
    docs = [doc for doc in docs if doc.get("status", "completed") != "in_progress"]
    if language_id:
        docs = [doc for doc in docs if doc.get("languageId") == language_id]
    if activity_type:
        docs = [doc for doc in docs if doc.get("activityType") == activity_type]
    docs.sort(key=lambda doc: doc.get("completedAt") or doc.get("startedAt") or "", reverse=True)
    total = len(docs)
    page = docs[offset : offset + limit]
    return {
        "items": [serialize_session(doc) for doc in page],
        "total": total,
        "limit": limit,
        "offset": offset,
        "hasMore": offset + limit < total,
    }


async def recent_mistakes(ctx: AppContext, user_id: str, limit: int = 5) -> list[dict[str, Any]]:
    docs = await ctx.store.query("userAnswers", where=[("userId", "==", user_id)])
    docs = [doc for doc in docs if doc.get("isCorrect") is False]
    docs.sort(key=lambda doc: doc.get("answeredAt") or "", reverse=True)
    return [
        {
            "id": doc["id"],
            "exerciseId": doc.get("exerciseId"),
            "lessonId": doc.get("lessonId"),
            "topic": doc.get("topic"),
            "question": doc.get("question"),
            "answer": doc.get("answer"),
            "correctAnswer": doc.get("correctAnswer"),
            "explanation": doc.get("explanation"),
            "answeredAt": doc.get("answeredAt"),
        }
        for doc in docs[:limit]
    ]


async def get_overview(ctx: AppContext, user: dict[str, Any], language_id: str) -> dict[str, Any]:
    language = language_by_id(language_id)
    if not language:
        language = await ctx.store.get("languages", language_id)
    progress = await get_progress_doc(ctx, user["id"], language_id)
    topics = serialize_topics(progress)
    sessions = await ctx.store.query("studySessions", where=[("userId", "==", user["id"])])
    sessions = [doc for doc in sessions if doc.get("languageId") == language_id]
    sessions.sort(key=lambda doc: doc.get("startedAt") or "", reverse=True)

    # Atividade dos últimos 7 dias (XP e sessões por dia)
    today = ctx.now()
    weekly: list[dict[str, Any]] = []
    for offset in range(6, -1, -1):
        day = (today - timedelta(days=offset))
        key = date_key(day, ctx.settings.timezone)
        day_sessions = [
            s
            for s in sessions
            if s.get("completedAt") and date_key(parse_iso(s["completedAt"]), ctx.settings.timezone) == key
        ]
        weekly.append(
            {
                "date": key,
                "sessions": len(day_sessions),
                "xp": sum(int(s.get("earnedXP", 0)) for s in day_sessions),
                "active": len(day_sessions) > 0,
            }
        )

    session_days = {
        date_key(parse_iso(s["completedAt"]), ctx.settings.timezone)
        for s in sessions
        if s.get("completedAt")
    }
    lesson_progress_docs = await ctx.store.query("lessonProgress", where=[("userId", "==", user["id"])])
    completed_lessons = len(
        [doc for doc in lesson_progress_docs if doc.get("completed") and doc.get("languageId") == language_id]
    )
    enrollments = await ctx.store.query("userLanguages", where=[("userId", "==", user["id"])])
    enrollment = next(
        (doc for doc in enrollments if doc.get("languageId") == language_id), None
    )
    achievement_docs = await ctx.store.query("userAchievements", where=[("userId", "==", user["id"])])

    total_answers = int(progress.get("totalAnswers", 0))
    correct_answers = int(progress.get("correctAnswers", 0))
    return {
        "language": {
            "id": language_id,
            "name": LANGUAGE_NAMES.get(language_id, language.get("name", language_id)),
            "flag": language.get("flag"),
        },
        "level": (enrollment or {}).get("currentLevel") or user.get("currentLevel"),
        "targetLevel": (enrollment or {}).get("targetLevel"),
        "mastery": topics,
        "weakTopics": weak_topics(progress),
        "recurringErrors": recurring_errors(progress),
        "totals": {
            "answers": total_answers,
            "correct": correct_answers,
            "accuracyPercent": round(correct_answers / total_answers * 100) if total_answers else 0,
            "sessions": len([s for s in sessions if s.get("status") != "in_progress"]),
            "studyDays": len(session_days),
            "completedLessons": completed_lessons,
        },
        "levelInfo": level_info(int(user.get("totalXP", 0))),
        "totalXP": int(user.get("totalXP", 0)),
        "currentStreak": int(user.get("currentStreak", 0)),
        "weeklyActivity": weekly,
        "recentSessions": [serialize_session(doc) for doc in sessions[:10]],
        "recentMistakes": await recent_mistakes(ctx, user["id"], 5),
        "achievements": {"unlocked": len(achievement_docs), "total": 11},
        "weeklyChallenges": weekly_challenges_progress(user, ctx.current_week()),
    }
