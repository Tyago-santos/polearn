from __future__ import annotations

from typing import Any
from urllib.parse import quote

from app.content.languages import LANGUAGE_NAMES
from app.context import AppContext
from app.core.errors import BadRequestError
from app.modules.gamification.service import serialize_user
from app.modules.progress.service import (
    get_progress_doc,
    recent_sessions,
    serialize_session,
    serialize_topics,
    weak_topics,
)
from app.modules.users.service import language_by_id


async def _user_vocabulary(ctx: AppContext, user_id: str, language_id: str) -> list[dict[str, Any]]:
    docs = await ctx.store.query("userVocabulary", where=[("userId", "==", user_id)])
    return [doc for doc in docs if doc.get("languageId") == language_id]


async def due_vocabulary_count(ctx: AppContext, user_id: str, language_id: str) -> int:
    now = ctx.now_iso()
    items = await _user_vocabulary(ctx, user_id, language_id)
    return len([doc for doc in items if not doc.get("nextReviewAt") or doc["nextReviewAt"] <= now])


async def lesson_status(
    ctx: AppContext, user_id: str, language_id: str
) -> dict[str, Any]:
    lessons = await ctx.store.query(
        "lessons", where=[("languageId", "==", language_id), ("status", "==", "published")]
    )
    progress_docs = await ctx.store.query("lessonProgress", where=[("userId", "==", user_id)])
    completed_ids = {
        doc["lessonId"]
        for doc in progress_docs
        if doc.get("completed") and doc.get("languageId") == language_id
    }
    return {
        "lessons": lessons,
        "completedIds": completed_ids,
        "progressByLesson": {doc["lessonId"]: doc for doc in progress_docs if doc.get("languageId") == language_id},
    }


def _pick_level_lessons(lessons: list[dict[str, Any]], level: str | None) -> list[dict[str, Any]]:
    if not level:
        return []
    exact = [lesson for lesson in lessons if lesson.get("level") == level]
    if exact:
        return exact
    order = ["A1", "A2", "B1", "B2", "C1", "C2"]
    try:
        idx = order.index(level)
    except ValueError:
        return []
    for candidate in order[:idx][::-1]:
        lower = [lesson for lesson in lessons if lesson.get("level") == candidate]
        if lower:
            return lower
    return []


async def build_recommendations(
    ctx: AppContext, user: dict[str, Any], language_id: str, *, limit: int = 5
) -> list[dict[str, Any]]:
    level = user.get("currentLevel")
    progress = await get_progress_doc(ctx, user["id"], language_id)
    topics = serialize_topics(progress)
    weak = weak_topics(progress)
    status = await lesson_status(ctx, user["id"], language_id)
    lessons = sorted(
        status["lessons"],
        key=lambda item: ({"A1": 0, "A2": 1, "B1": 2, "B2": 3, "C1": 4, "C2": 5}.get(item.get("level"), 9), item.get("order", 0)),
    )
    completed_ids: set[str] = status["completedIds"]
    level_lessons = _pick_level_lessons(lessons, level)
    next_lesson = next((lesson for lesson in level_lessons if lesson["id"] not in completed_ids), None)
    if next_lesson is None:
        next_lesson = next((lesson for lesson in lessons if lesson["id"] not in completed_ids), None)

    now_iso = ctx.now_iso()
    vocab_items = await _user_vocabulary(ctx, user["id"], language_id)
    due = [doc for doc in vocab_items if not doc.get("nextReviewAt") or doc["nextReviewAt"] <= now_iso]
    serialized_user = serialize_user(ctx, user)
    today = serialized_user["today"]
    total_xp = int(user.get("totalXP", 0))

    recommendations: list[dict[str, Any]] = []

    if weak:
        topic = weak[0]["topic"]
        mastery = weak[0]["masteryPercent"]
        recommendations.append(
            {
                "id": "weak-topic",
                "type": "weak_topic",
                "title": f"Foco do dia: {topic}",
                "message": f"Você está com dificuldades em {topic} ({mastery}% de domínio). Que tal praticar um pouco?",
                "action": {
                    "label": "Praticar agora",
                    "route": f"/practice?topic={quote(topic)}&level={quote(level or 'A1')}",
                },
                "reason": f"Domínio estimado de {mastery}% em {topic}",
                "priority": 95,
            }
        )

    if due:
        recommendations.append(
            {
                "id": "vocab-review",
                "type": "vocabulary",
                "title": "Revisão de vocabulário",
                "message": f"Você tem {len(due)} palavra{'s' if len(due) != 1 else ''} pronta{'s' if len(due) != 1 else ''} para revisar hoje. Uma revisão rápida ajuda a fixar o conteúdo.",
                "action": {"label": "Revisar flashcards", "route": "/vocabulary/review"},
                "reason": f"{len(due)} cartões agendados para revisão",
                "priority": 85,
            }
        )

    if not today["completed"]:
        remaining = max(0, today["goalXP"] - today["xp"])
        recommendations.append(
            {
                "id": "daily-goal",
                "type": "daily_goal",
                "title": "Meta diária",
                "message": (
                    f"Você ainda não estudou hoje. Faltam {remaining} XP para concluir sua meta diária."
                    if today["xp"] == 0
                    else f"Você já ganhou {today['xp']} XP hoje. Faltam {remaining} XP para bater a meta diária."
                ),
                "action": (
                    {"label": "Continuar lição", "route": f"/lessons/{next_lesson['id']}"}
                    if next_lesson
                    else {"label": "Praticar com IA", "route": "/practice"}
                ),
                "reason": "Meta diária em andamento",
                "priority": 75,
            }
        )

    if next_lesson:
        recommendations.append(
            {
                "id": "next-lesson",
                "type": "lesson",
                "title": next_lesson["title"],
                "message": f"Próxima lição da sua trilha de {LANGUAGE_NAMES.get(language_id, language_id)} ({next_lesson['level']}): {next_lesson['description']}",
                "action": {"label": "Começar lição", "route": f"/lessons/{next_lesson['id']}"},
                "reason": "Sequência da trilha do nível atual",
                "priority": 70,
            }
        )
    else:
        recommendations.append(
            {
                "id": "ai-practice",
                "type": "practice",
                "title": "Prática personalizada",
                "message": "Você concluiu as lições disponíveis deste nível. Que tal gerar exercícios personalizados com o Professor IA?",
                "action": {"label": "Gerar exercícios", "route": "/practice"},
                "reason": "Trilha concluída",
                "priority": 65,
            }
        )

    weak_grammar = [item for item in weak if item["topic"] != "Vocabulário"]
    if weak and weak_grammar:
        topic = weak_grammar[0]["topic"]
        recommendations.append(
            {
                "id": "weak-explanation",
                "type": "teacher",
                "title": f"Revisar {topic} com o professor",
                "message": f"Peça ao Professor IA uma explicação de {topic} adaptada ao seu nível e depois refaça os exercícios que errou.",
                "action": {"label": "Abrir Professor IA", "route": f"/teacher?mode=duvidas&prompt={quote('Explique ' + topic)}"},
                "reason": "Erros recorrentes detectados",
                "priority": 60,
            }
        )

    day_number = ctx.now().timetuple().tm_yday
    if day_number % 2 == 0:
        recommendations.append(
            {
                "id": "listening",
                "type": "listening",
                "title": "Compreensão auditiva",
                "message": "Hoje recomendamos uma atividade de compreensão auditiva para treinar seu ouvido.",
                "action": {"label": "Ouvir agora", "route": "/listening"},
                "reason": "Equilíbrio entre habilidades",
                "priority": 50,
            }
        )
    else:
        has_reading = bool(
            await ctx.store.query(
                "readingTexts", where=[("languageId", "==", language_id), ("level", "==", level or "A1")]
            )
        )
        recommendations.append(
            {
                "id": "reading",
                "type": "reading",
                "title": "Leitura guiada",
                "message": "Hoje recomendamos uma atividade de leitura e interpretação para ampliar seu vocabulário em contexto.",
                "action": {"label": "Ler agora", "route": "/reading"},
                "reason": "Equilíbrio entre habilidades",
                "priority": 50 if has_reading else 45,
            }
        )

    improved = [
        topic
        for topic in topics
        if topic["attempts"] >= 1 and topic["masteryPercent"] >= 80 and topic["correct"] >= 2
    ]
    if improved:
        names = ", ".join(topic["topic"] for topic in improved[:2])
        recommendations.append(
            {
                "id": "praise",
                "type": "praise",
                "title": "Você está evoluindo!",
                "message": f"Você melhorou seu desempenho em {names}. Continue assim!",
                "action": {"label": "Ver meu progresso", "route": "/progress"},
                "reason": "Domínio alto em conteúdos praticados",
                "priority": 40,
            }
        )
    elif total_xp == 0:
        recommendations.append(
            {
                "id": "welcome",
                "type": "welcome",
                "title": "Bem-vindo(a) ao PoLearn!",
                "message": "Comece pela sua primeira lição. Cada exercício vale XP e alimenta suas recomendações.",
                "action": (
                    {"label": "Começar agora", "route": f"/lessons/{next_lesson['id']}"}
                    if next_lesson
                    else {"label": "Aprender", "route": "/learn"}
                ),
                "reason": "Primeiro acesso",
                "priority": 35,
            }
        )

    recommendations.sort(key=lambda item: item["priority"], reverse=True)
    return recommendations[:limit]


async def get_dashboard(ctx: AppContext, user: dict[str, Any]) -> dict[str, Any]:
    language_id = user.get("activeLanguageId")
    if not language_id:
        raise BadRequestError(
            "Escolha um idioma para acessar o painel.", code="language_not_selected"
        )
    language = language_by_id(language_id) or {"id": language_id, "name": language_id}
    status = await lesson_status(ctx, user["id"], language_id)
    lessons = sorted(status["lessons"], key=lambda item: (item.get("level", ""), item.get("order", 0)))
    completed_ids: set[str] = status["completedIds"]
    level_lessons = _pick_level_lessons(lessons, user.get("currentLevel"))
    completed_in_level = len([lesson for lesson in level_lessons if lesson["id"] in completed_ids])
    next_lesson = next((lesson for lesson in level_lessons if lesson["id"] not in completed_ids), None)
    if next_lesson is None:
        next_lesson = next((lesson for lesson in lessons if lesson["id"] not in completed_ids), None)

    progress = await get_progress_doc(ctx, user["id"], language_id)
    topics = serialize_topics(progress)
    average_mastery = (
        round(sum(topic["mastery"] for topic in topics) / len(topics) * 100) if topics else 0
    )
    sessions = await recent_sessions(ctx, user["id"], language_id=language_id, limit=10)
    completed_sessions = [s for s in sessions if s.get("status", "completed") != "in_progress"]
    last_session = completed_sessions[0] if completed_sessions else None
    last_lesson_session = next(
        (s for s in completed_sessions if s.get("activityType") == "lesson" and s.get("lessonId")),
        None,
    )

    if last_session:
        if last_lesson_session:
            continue_action = {
                "label": "Continuar última lição",
                "route": f"/lessons/{last_lesson_session['lessonId']}",
                "type": "lesson",
            }
        else:
            route_map = {
                "practice": "/practice",
                "vocabulary_review": "/vocabulary/review",
                "conversation": "/conversation",
                "reading": "/reading",
                "listening": "/listening",
                "writing": "/writing",
                "teacher": "/teacher",
            }
            route = route_map.get(last_session.get("activityType", ""), "/learn")
            continue_action = {
                "label": "Continuar de onde parou",
                "route": route,
                "type": last_session.get("activityType"),
            }
    elif next_lesson:
        continue_action = {
            "label": "Começar primeira lição",
            "route": f"/lessons/{next_lesson['id']}",
            "type": "lesson",
        }
    else:
        continue_action = {"label": "Explorar atividades", "route": "/learn", "type": "learn"}

    due_count = await due_vocabulary_count(ctx, user["id"], language_id)
    enrollments = await ctx.store.query("userLanguages", where=[("userId", "==", user["id"])])
    enrollment = next((doc for doc in enrollments if doc.get("languageId") == language_id), None)

    return {
        "user": serialize_user(ctx, user),
        "language": {
            "id": language["id"],
            "name": LANGUAGE_NAMES.get(language["id"], language.get("name")),
            "flag": language.get("flag"),
        },
        "enrollment": {
            "currentLevel": (enrollment or {}).get("currentLevel") or user.get("currentLevel"),
            "targetLevel": (enrollment or {}).get("targetLevel"),
            "startedAt": (enrollment or {}).get("startedAt"),
        },
        "progress": {
            "averageMasteryPercent": average_mastery,
            "topicsPracticed": len(topics),
            "lessonsTotal": len(level_lessons),
            "lessonsCompleted": completed_in_level,
            "lessonsPercent": round(completed_in_level / len(level_lessons) * 100) if level_lessons else 0,
            "weakTopics": weak_topics(progress)[:3],
        },
        "nextLesson": (
            {
                "id": next_lesson["id"],
                "title": next_lesson["title"],
                "description": next_lesson.get("description"),
                "level": next_lesson.get("level"),
                "topic": next_lesson.get("topic"),
                "estimatedMinutes": next_lesson.get("estimatedMinutes"),
            }
            if next_lesson
            else None
        ),
        "continueAction": continue_action,
        "dueVocabulary": due_count,
        "recommendations": await build_recommendations(ctx, user, language_id, limit=5),
        "recentActivities": [serialize_session(doc) for doc in completed_sessions[:5]],
        "lastSession": serialize_session(last_session) if last_session else None,
    }
