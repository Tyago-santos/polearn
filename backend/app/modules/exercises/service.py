from __future__ import annotations

import random
from typing import Any

from app.ai.schemas import GeneratedExercise
from app.content.languages import CEFR_LEVELS, LANGUAGE_NAMES
from app.context import AppContext
from app.core.answers import public_exercise
from app.core.errors import AiQuotaExceededError, AiServiceError, BadRequestError, NotFoundError
from app.core.ids import new_id
from app.modules.progress.service import get_progress_doc, recurring_errors, weak_topics
from app.modules.users.service import language_by_id

ALL_EXERCISE_TYPES = [
    "multiple_choice",
    "fill_blank",
    "order_words",
    "translate",
    "identify_error",
    "matching",
    "drag_drop",
]


def _generated_to_exercise(
    generated: GeneratedExercise, *, language_id: str, level: str, topic: str | None, user_id: str
) -> dict[str, Any]:
    exercise_id = f"gen-{new_id()}"
    data: dict[str, Any] = {
        "id": exercise_id,
        "lessonId": None,
        "languageId": language_id,
        "level": level,
        "topic": topic or generated.topic or "Prática personalizada",
        "type": generated.type,
        "question": generated.question,
        "correctAnswer": generated.correctAnswer,
        "explanation": generated.explanation,
        "difficulty": generated.difficulty,
        "points": 10,
        "source": "ai",
        "createdBy": user_id,
    }
    if generated.options is not None:
        data["options"] = generated.options
    if generated.acceptAnswers:
        data["acceptAnswers"] = generated.acceptAnswers
    if generated.pairs is not None:
        data["pairs"] = [{"left": pair.left, "right": pair.right} for pair in generated.pairs]
    return data


def _bank_to_exercise(source: dict[str, Any]) -> dict[str, Any]:
    exercise_id = f"bank-{new_id()}"
    data = {
        **source,
        "id": exercise_id,
        "source": "bank",
    }
    data.pop("_score", None)
    return data


async def _pick_from_bank(
    ctx: AppContext,
    *,
    language_id: str,
    level: str,
    topic: str | None,
    count: int,
    weak_topic_names: list[str],
) -> list[dict[str, Any]]:
    bank = await ctx.store.query("exercises", where=[("languageId", "==", language_id)])
    if not bank:
        return []
    rng = random.Random(f"{language_id}:{level}:{topic}:{ctx.now_iso()[:13]}")

    def score_item(item: dict[str, Any]) -> tuple[int, int, int]:
        item_topic = (item.get("topic") or "").lower()
        topic_match = 1 if topic and (topic.lower() in item_topic or item_topic in topic.lower()) else 0
        weak_match = 1 if not topic and any(w.lower() == item_topic for w in weak_topic_names) else 0
        level_match = 1 if item.get("level") == level else 0
        return (topic_match, weak_match, level_match)

    scored = [(score_item(item), item) for item in bank]
    scored.sort(key=lambda pair: (pair[0], rng.random()), reverse=True)
    # Prefere itens que atendem ao filtro; se não houver suficientes, completa com o restante
    selected: list[dict[str, Any]] = []
    if topic:
        selected = [item for score, item in scored if score[0] == 1]
        if len(selected) < count:
            selected += [item for score, item in scored if score[0] == 0 and score[2] == 1]
    else:
        selected = [item for score, item in scored if score[1] == 1 or score[2] == 1]
    seen_ids: set[str] = set()
    unique: list[dict[str, Any]] = []
    for item in selected:
        if item["id"] not in seen_ids:
            seen_ids.add(item["id"])
            unique.append(item)
    if len(unique) < count:
        for _, item in scored:
            if item["id"] not in seen_ids:
                seen_ids.add(item["id"])
                unique.append(item)
            if len(unique) >= count:
                break
    return unique[:count]


async def create_practice_session(
    ctx: AppContext,
    user: dict[str, Any],
    *,
    language_id: str | None = None,
    topic: str | None = None,
    level: str | None = None,
    count: int = 5,
    types: list[str] | None = None,
) -> dict[str, Any]:
    lang_id = language_id or user.get("activeLanguageId")
    if not lang_id:
        raise BadRequestError("Selecione um idioma para praticar.", code="language_not_selected")
    language = language_by_id(lang_id)
    if not language:
        raise NotFoundError("Idioma não encontrado.")
    practice_level = level or user.get("currentLevel") or "A1"
    if practice_level not in CEFR_LEVELS:
        raise BadRequestError("Nível inválido.")
    chosen_types = [item for item in (types or ALL_EXERCISE_TYPES) if item in ALL_EXERCISE_TYPES]
    if not chosen_types:
        chosen_types = ALL_EXERCISE_TYPES
    if count < 1 or count > 10:
        raise BadRequestError("A quantidade de exercícios deve ser entre 1 e 10.")
    clean_topic = (topic or "").strip()[:80] or None

    progress = await get_progress_doc(ctx, user["id"], lang_id)
    weak = weak_topics(progress)
    errors = recurring_errors(progress)
    context = {
        "languageId": lang_id,
        "level": practice_level,
        "weakTopics": [item["topic"] for item in weak[:3]],
        "recurringErrors": [item["topic"] for item in errors[:3]],
    }

    exercises: list[dict[str, Any]] = []
    source = "bank"
    ai_error: str | None = None

    if not ctx.ai.is_stub:
        try:
            generated = await ctx.ai.generate_exercises(
                user["id"],
                language_name=LANGUAGE_NAMES.get(lang_id, lang_id),
                level=practice_level,
                topic=clean_topic,
                count=count,
                types=chosen_types,
                context=context,
            )
            if generated:
                exercises = [
                    _generated_to_exercise(
                        item,
                        language_id=lang_id,
                        level=practice_level,
                        topic=clean_topic or item.topic,
                        user_id=user["id"],
                    )
                    for item in generated[:count]
                ]
                source = "ai"
        except AiQuotaExceededError:
            raise
        except AiServiceError as exc:
            ai_error = exc.message

    if not exercises:
        bank_items = await _pick_from_bank(
            ctx,
            language_id=lang_id,
            level=practice_level,
            topic=clean_topic,
            count=count,
            weak_topic_names=[item["topic"] for item in weak[:3]],
        )
        exercises = [_bank_to_exercise(item) for item in bank_items]
        source = "bank"

    if not exercises:
        raise NotFoundError(
            "Ainda não há exercícios disponíveis para este idioma. Experimente uma lição da trilha."
        )

    # Snapshot privado dos exercícios da sessão (gabarito nunca vai ao cliente)
    for exercise in exercises:
        exercise["sessionId"] = "pending"
    session_id = new_id()
    for exercise in exercises:
        exercise["sessionId"] = session_id
        payload = {k: v for k, v in exercise.items() if k != "id"}
        await ctx.store.set("sessionExercises", exercise["id"], payload)

    session = {
        "userId": user["id"],
        "languageId": lang_id,
        "activityType": "practice",
        "lessonId": None,
        "title": f"Prática: {clean_topic}" if clean_topic else "Prática personalizada",
        "topic": clean_topic or "Prática personalizada",
        "source": source,
        "exerciseCollection": "sessionExercises",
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
        "title": session["title"],
        "topic": session["topic"],
        "languageId": lang_id,
        "level": practice_level,
        "source": source,
        "aiError": ai_error,
        "exercises": [public_exercise(exercise) for exercise in exercises],
        "totalQuestions": len(exercises),
        "xpPerCorrect": ctx.settings.xp_exercise,
    }
