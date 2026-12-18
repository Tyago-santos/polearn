from __future__ import annotations

from typing import Any

from app.content.languages import CEFR_LEVELS, LANGUAGE_NAMES
from app.context import AppContext
from app.core.answers import check_answer, public_exercise
from app.core.errors import BadRequestError, ConflictError, NotFoundError
from app.core.ids import new_id, pair_id
from app.modules.gamification.service import level_info, record_activity
from app.modules.progress.service import record_results, serialize_session
from app.modules.users.service import language_by_id

LEVEL_ORDER = {level: index for index, level in enumerate(CEFR_LEVELS)}


def _lesson_public(lesson: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": lesson["id"],
        "languageId": lesson.get("languageId"),
        "level": lesson.get("level"),
        "order": lesson.get("order", 0),
        "title": lesson.get("title"),
        "topic": lesson.get("topic"),
        "description": lesson.get("description"),
        "status": lesson.get("status", "published"),
        "estimatedMinutes": lesson.get("estimatedMinutes", 10),
    }


async def list_lessons(
    ctx: AppContext, user: dict[str, Any], language_id: str, level: str | None = None
) -> dict[str, Any]:
    language = language_by_id(language_id)
    if not language:
        raise NotFoundError("Idioma não encontrado.")
    lessons = await ctx.store.query(
        "lessons", where=[("languageId", "==", language_id), ("status", "==", "published")]
    )
    lessons.sort(key=lambda item: (LEVEL_ORDER.get(item.get("level", ""), 9), item.get("order", 0)))
    progress_docs = await ctx.store.query("lessonProgress", where=[("userId", "==", user["id"])])
    progress_map = {
        doc["lessonId"]: doc for doc in progress_docs if doc.get("languageId") == language_id
    }
    exercises = await ctx.store.query("exercises", where=[("languageId", "==", language_id)])
    exercise_counts: dict[str, int] = {}
    for exercise in exercises:
        lesson_id = exercise.get("lessonId")
        if lesson_id:
            exercise_counts[lesson_id] = exercise_counts.get(lesson_id, 0) + 1

    levels_meta: list[dict[str, Any]] = []
    for cefr in CEFR_LEVELS:
        items = [lesson for lesson in lessons if lesson.get("level") == cefr]
        if not items:
            continue
        completed = len([lesson for lesson in items if progress_map.get(lesson["id"], {}).get("completed")])
        levels_meta.append(
            {"level": cefr, "total": len(items), "completed": completed, "available": True}
        )

    filtered = lessons
    if level:
        if level not in CEFR_LEVELS:
            raise BadRequestError("Nível inválido.")
        filtered = [lesson for lesson in lessons if lesson.get("level") == level]

    # Se o idioma não tem conteúdo no nível pedido, devolve lista vazia (frontend mostra estado vazio)
    result = []
    for lesson in filtered:
        progress = progress_map.get(lesson["id"]) or {}
        result.append(
            {
                **_lesson_public(lesson),
                "exerciseCount": exercise_counts.get(lesson["id"], 0),
                "completed": bool(progress.get("completed")),
                "bestScore": progress.get("bestScore"),
                "attempts": int(progress.get("attempts", 0)),
                "completedAt": progress.get("completedAt"),
            }
        )
    return {
        "language": {
            "id": language["id"],
            "name": LANGUAGE_NAMES.get(language_id, language.get("name")),
            "flag": language.get("flag"),
        },
        "level": level,
        "levels": levels_meta,
        "lessons": result,
        "totalLessons": len(result),
        "completedLessons": len([item for item in result if item["completed"]]),
    }


async def get_lesson(ctx: AppContext, user: dict[str, Any], lesson_id: str) -> dict[str, Any]:
    lesson = await ctx.store.get("lessons", lesson_id)
    if not lesson or lesson.get("status", "published") != "published":
        raise NotFoundError("Lição não encontrada.")
    exercises = await ctx.store.query("exercises", where=[("lessonId", "==", lesson_id)])
    exercises.sort(key=lambda item: item.get("order", 0))
    progress = await ctx.store.get(
        "lessonProgress", pair_id(user["id"], lesson_id)
    )
    enrollment = await ctx.store.get(
        "userLanguages", pair_id(user["id"], lesson.get("languageId", ""))
    )
    return {
        "lesson": {
            **_lesson_public(lesson),
            "content": lesson.get("content") or {},
        },
        "exercises": [public_exercise(exercise) for exercise in exercises],
        "progress": {
            "completed": bool((progress or {}).get("completed")),
            "bestScore": (progress or {}).get("bestScore"),
            "attempts": int((progress or {}).get("attempts", 0)),
            "completedAt": (progress or {}).get("completedAt"),
        },
        "userLevel": (enrollment or {}).get("currentLevel") or user.get("currentLevel"),
        "xp": {
            "perCorrect": ctx.settings.xp_exercise,
            "lessonBonus": ctx.settings.xp_lesson,
        },
    }


async def start_lesson_session(ctx: AppContext, user: dict[str, Any], lesson_id: str) -> dict[str, Any]:
    lesson = await ctx.store.get("lessons", lesson_id)
    if not lesson or lesson.get("status", "published") != "published":
        raise NotFoundError("Lição não encontrada.")
    exercises = await ctx.store.query("exercises", where=[("lessonId", "==", lesson_id)])
    exercises.sort(key=lambda item: item.get("order", 0))
    if not exercises:
        raise BadRequestError("Esta lição ainda não possui exercícios.")
    session_id = new_id()
    session = {
        "userId": user["id"],
        "languageId": lesson["languageId"],
        "activityType": "lesson",
        "lessonId": lesson_id,
        "title": lesson["title"],
        "topic": lesson.get("topic"),
        "exerciseCollection": "exercises",
        "exerciseIds": [exercise["id"] for exercise in exercises],
        "status": "in_progress",
        "startedAt": ctx.now_iso(),
        "completedAt": None,
        "totalQuestions": len(exercises),
        "correctAnswers": 0,
        "incorrectAnswers": 0,
        "earnedXP": 0,
    }
    await ctx.store.set("studySessions", session_id, session)
    return {
        "sessionId": session_id,
        "lessonId": lesson_id,
        "startedAt": session["startedAt"],
        "totalQuestions": len(exercises),
        "exercises": [public_exercise(exercise) for exercise in exercises],
    }


async def _load_session_exercises(
    ctx: AppContext, session: dict[str, Any]
) -> list[dict[str, Any]]:
    collection = session.get("exerciseCollection") or "exercises"
    exercises: list[dict[str, Any]] = []
    for exercise_id in session.get("exerciseIds") or []:
        doc = await ctx.store.get(collection, exercise_id)
        if doc:
            exercises.append(doc)
    return exercises


async def submit_session(
    ctx: AppContext,
    user: dict[str, Any],
    session_id: str,
    answers: list[dict[str, Any]],
    duration_seconds: int | None = None,
) -> dict[str, Any]:
    session = await ctx.store.get("studySessions", session_id)
    if not session or session.get("userId") != user["id"]:
        raise NotFoundError("Sessão de estudo não encontrada.")
    if session.get("status") == "completed":
        raise ConflictError("Esta sessão já foi finalizada.", code="session_already_completed")

    exercises = await _load_session_exercises(ctx, session)
    if not exercises:
        raise BadRequestError("Não foi possível carregar os exercícios da sessão.")

    answer_map: dict[str, Any] = {}
    for item in answers:
        if isinstance(item, dict) and item.get("exerciseId") is not None:
            answer_map[str(item["exerciseId"])] = item.get("answer")
    valid_ids = {exercise["id"] for exercise in exercises}
    has_any_answer = any(
        exercise_id in valid_ids
        and answer is not None
        and answer != ""
        and answer != []
        and answer != {}
        for exercise_id, answer in answer_map.items()
    )
    if not has_any_answer:
        raise BadRequestError("Responda ao menos um exercício antes de enviar.")

    now = ctx.now_iso()
    corrections: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []
    correct_count = 0
    language_id = session.get("languageId") or user.get("activeLanguageId")
    if not language_id:
        raise BadRequestError("Sessão sem idioma associado.")

    for exercise in exercises:
        exercise_id = exercise["id"]
        given = answer_map.get(exercise_id)
        is_correct = check_answer(exercise, given) if exercise_id in answer_map else False
        if is_correct:
            correct_count += 1
        topic = exercise.get("topic") or session.get("topic") or "Geral"
        results.append({"topic": topic, "isCorrect": is_correct})
        await ctx.store.set(
            "userAnswers",
            new_id(),
            {
                "userId": user["id"],
                "exerciseId": exercise_id,
                "lessonId": exercise.get("lessonId") or session.get("lessonId"),
                "sessionId": session_id,
                "languageId": language_id,
                "answer": given,
                "isCorrect": is_correct,
                "topic": topic,
                "question": exercise.get("question"),
                "correctAnswer": exercise.get("correctAnswer"),
                "explanation": exercise.get("explanation"),
                "answeredAt": now,
            },
        )
        corrections.append(
            {
                "exerciseId": exercise_id,
                "isCorrect": is_correct,
                "userAnswer": given,
                "correctAnswer": exercise.get("correctAnswer"),
                "explanation": exercise.get("explanation"),
                "topic": topic,
                "question": exercise.get("question"),
            }
        )

    total = len(exercises)
    incorrect_count = total - correct_count
    score_percent = round(correct_count / total * 100) if total else 0

    progress_result = await record_results(ctx, user["id"], language_id, results)

    activity_type = session.get("activityType") or "lesson"
    base_xp = correct_count * ctx.settings.xp_exercise
    counters: dict[str, int] = {"exercises": total}
    lesson_progress = None
    if activity_type == "lesson":
        lesson_completed = correct_count > 0
        if lesson_completed:
            base_xp += ctx.settings.xp_lesson
        lesson_id = session.get("lessonId")
        if lesson_id:
            progress_id = pair_id(user["id"], lesson_id)
            existing = await ctx.store.get("lessonProgress", progress_id)
            was_completed = bool((existing or {}).get("completed"))
            if lesson_completed and not was_completed:
                counters["lessons"] = 1
            lesson_progress = {
                "userId": user["id"],
                "lessonId": lesson_id,
                "languageId": language_id,
                "completed": was_completed or lesson_completed,
                "bestScore": max(int((existing or {}).get("bestScore", 0)), score_percent),
                "lastScore": score_percent,
                "attempts": int((existing or {}).get("attempts", 0)) + 1,
                "completedAt": (existing or {}).get("completedAt") or (now if lesson_completed else None),
                "lastAttemptAt": now,
                "updatedAt": now,
            }
            await ctx.store.set("lessonProgress", progress_id, lesson_progress)

    activity = await record_activity(
        ctx, user, base_xp=base_xp, counters=counters, language_id=language_id
    )

    completed_at = ctx.now_iso()
    session_update = {
        **session,
        "status": "completed",
        "completedAt": completed_at,
        "totalQuestions": total,
        "correctAnswers": correct_count,
        "incorrectAnswers": incorrect_count,
        "scorePercent": score_percent,
        "earnedXP": activity["xpEarned"],
        "baseXP": base_xp,
        "durationSeconds": duration_seconds,
    }
    session_update.pop("id", None)
    await ctx.store.set("studySessions", session_id, session_update)

    return {
        "sessionId": session_id,
        "activityType": activity_type,
        "lessonId": session.get("lessonId"),
        "languageId": language_id,
        "title": session.get("title"),
        "topic": session.get("topic"),
        "total": total,
        "correct": correct_count,
        "incorrect": incorrect_count,
        "scorePercent": score_percent,
        "xp": activity,
        "level": level_info(activity["totalXP"]),
        "corrections": corrections,
        "masteryChanges": progress_result["changes"],
        "lessonProgress": lesson_progress,
        "completedAt": completed_at,
        "session": serialize_session({**session_update, "id": session_id}),
    }
