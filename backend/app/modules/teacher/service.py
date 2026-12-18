from __future__ import annotations

from typing import Any

from app.content.languages import LANGUAGE_NAMES
from app.context import AppContext
from app.core.errors import BadRequestError, NotFoundError
from app.core.ids import new_id
from app.modules.gamification.service import level_info, record_activity
from app.modules.progress.service import (
    get_progress_doc,
    recent_sessions,
    recurring_errors,
    serialize_session,
    weak_topics,
)
from app.modules.users.service import language_by_id

TEACHER_MODES = [
    {
        "id": "duvidas",
        "title": "Tirar dúvidas",
        "description": "Pergunte sobre gramática, vocabulário ou pronúncia.",
        "icon": "help-circle",
        "placeholder": "Ex.: Qual é a diferença entre do e does?",
    },
    {
        "id": "professor",
        "title": "Professor",
        "description": "Aprenda um conteúdo passo a passo com exemplos.",
        "icon": "graduation-cap",
        "placeholder": "Ex.: Me explique o Simple Past como se eu fosse iniciante.",
    },
    {
        "id": "corretor",
        "title": "Corretor",
        "description": "Envie frases ou textos e receba correções explicadas.",
        "icon": "spell-check",
        "placeholder": "Escreva sua frase ou texto em inglês para eu corrigir...",
    },
    {
        "id": "conversacao",
        "title": "Conversação",
        "description": "Pratique diálogos com correções leves.",
        "icon": "messages-square",
        "placeholder": "Hi! Let's practice a conversation...",
    },
    {
        "id": "exercicios",
        "title": "Exercícios",
        "description": "Receba exercícios personalizados e correção.",
        "icon": "pencil",
        "placeholder": "Ex.: Quero praticar Simple Past.",
    },
    {
        "id": "preparacao",
        "title": "Preparação",
        "description": "Organize estudos para provas e avaliações.",
        "icon": "target",
        "placeholder": "Ex.: Tenho uma prova de inglês na sexta-feira. Como me preparar?",
    },
]
MODE_IDS = {mode["id"] for mode in TEACHER_MODES}
MODE_TITLES = {mode["id"]: mode["title"] for mode in TEACHER_MODES}


def _public_conversation(doc: dict[str, Any], *, include_messages: bool = True) -> dict[str, Any]:
    result = {
        "id": doc["id"],
        "title": doc.get("title") or "Conversa com Professor IA",
        "mode": doc.get("mode", "duvidas"),
        "modeTitle": MODE_TITLES.get(doc.get("mode", "duvidas"), "Tirar dúvidas"),
        "languageId": doc.get("languageId"),
        "createdAt": doc.get("createdAt"),
        "updatedAt": doc.get("updatedAt"),
        "messageCount": len(doc.get("messages") or []),
    }
    if include_messages:
        result["messages"] = doc.get("messages") or []
    else:
        messages = doc.get("messages") or []
        result["lastMessagePreview"] = messages[-1].get("content", "")[:120] if messages else ""
    return result


async def build_student_context(
    ctx: AppContext, user: dict[str, Any], language_id: str
) -> dict[str, Any]:
    language = language_by_id(language_id) or {}
    progress = await get_progress_doc(ctx, user["id"], language_id)
    weak = weak_topics(progress)
    errors = recurring_errors(progress)

    lesson_progress = await ctx.store.query(
        "lessonProgress", where=[("userId", "==", user["id"])]
    )
    completed_ids = [
        doc["lessonId"]
        for doc in lesson_progress
        if doc.get("completed") and doc.get("languageId") == language_id
    ]
    completed_titles: list[str] = []
    for lesson_id in completed_ids[:20]:
        lesson = await ctx.store.get("lessons", lesson_id)
        if lesson:
            completed_titles.append(f"{lesson.get('level')} - {lesson.get('title')}")

    vocab_docs = await ctx.store.query("userVocabulary", where=[("userId", "==", user["id"])])
    vocab_docs = [doc for doc in vocab_docs if doc.get("languageId") == language_id]
    vocab_docs.sort(key=lambda doc: (-int(doc.get("masteryLevel", 0)), doc.get("word", "")))
    learned_vocab = [doc.get("word") for doc in vocab_docs[:20] if doc.get("word")]

    sessions = await recent_sessions(ctx, user["id"], language_id=language_id, limit=6)
    recent = [
        {
            "activity": item.get("title") or item.get("activityType"),
            "type": item.get("activityType"),
            "scorePercent": item.get("scorePercent"),
            "date": item.get("completedAt"),
        }
        for item in (serialize_session(session) for session in sessions)
    ]

    recent_mistakes_docs = await ctx.store.query("userAnswers", where=[("userId", "==", user["id"])])
    mistakes = [
        doc
        for doc in recent_mistakes_docs
        if doc.get("languageId") == language_id and doc.get("isCorrect") is False
    ]
    mistakes.sort(key=lambda doc: doc.get("answeredAt") or "", reverse=True)
    recent_mistakes = [
        {
            "topic": doc.get("topic"),
            "question": doc.get("question"),
            "studentAnswer": doc.get("answer"),
            "correctAnswer": doc.get("correctAnswer"),
        }
        for doc in mistakes[:5]
    ]

    mastery_practiced = len(progress.get("topics") or {})
    return {
        "language": LANGUAGE_NAMES.get(language_id, language.get("name", language_id)),
        "languageId": language_id,
        "level": user.get("currentLevel") or "A1",
        "goal": "Aprender e evoluir com consistência",
        "streakDays": int(user.get("currentStreak", 0)),
        "totalXP": int(user.get("totalXP", 0)),
        "masteryTopicsPracticed": mastery_practiced,
        "completedLessons": completed_titles,
        "weakTopics": [item["topic"] for item in weak[:4]],
        "weakTopicsDetail": [
            {"topic": item["topic"], "masteryPercent": item["masteryPercent"]} for item in weak[:4]
        ],
        "recurringErrors": errors[:4],
        "vocabularyLearned": learned_vocab,
        "vocabularyCount": len(vocab_docs),
        "recentActivities": recent,
        "recentMistakes": recent_mistakes,
    }


async def create_conversation(
    ctx: AppContext, user: dict[str, Any], mode: str, title: str | None = None
) -> dict[str, Any]:
    if mode not in MODE_IDS:
        raise BadRequestError("Modo de professor inválido.")
    language_id = user.get("activeLanguageId")
    if not language_id:
        raise BadRequestError("Selecione um idioma para falar com o professor.", code="language_not_selected")
    now = ctx.now_iso()
    conversation_id = new_id()
    doc = {
        "userId": user["id"],
        "languageId": language_id,
        "mode": mode,
        "title": (title or f"{MODE_TITLES[mode]}").strip()[:80],
        "messages": [],
        "createdAt": now,
        "updatedAt": now,
    }
    await ctx.store.set("teacherConversations", conversation_id, doc)
    return {"conversation": _public_conversation({**doc, "id": conversation_id})}


async def list_conversations(ctx: AppContext, user: dict[str, Any]) -> list[dict[str, Any]]:
    docs = await ctx.store.query("teacherConversations", where=[("userId", "==", user["id"])])
    docs.sort(key=lambda doc: doc.get("updatedAt") or "", reverse=True)
    return [_public_conversation(doc, include_messages=False) for doc in docs[:50]]


async def _get_owned_conversation(
    ctx: AppContext, user: dict[str, Any], conversation_id: str
) -> dict[str, Any]:
    doc = await ctx.store.get("teacherConversations", conversation_id)
    if not doc or doc.get("userId") != user["id"]:
        raise NotFoundError("Conversa não encontrada.")
    return doc


async def get_conversation(
    ctx: AppContext, user: dict[str, Any], conversation_id: str
) -> dict[str, Any]:
    doc = await _get_owned_conversation(ctx, user, conversation_id)
    return {"conversation": _public_conversation(doc)}


async def delete_conversation(
    ctx: AppContext, user: dict[str, Any], conversation_id: str
) -> dict[str, Any]:
    await _get_owned_conversation(ctx, user, conversation_id)
    await ctx.store.delete("teacherConversations", conversation_id)
    return {"deleted": True, "id": conversation_id}


async def send_message(
    ctx: AppContext, user: dict[str, Any], conversation_id: str, content: str
) -> dict[str, Any]:
    clean = content.strip()
    if not clean:
        raise BadRequestError("Escreva uma mensagem.")
    if len(clean) > 4000:
        raise BadRequestError("Mensagem muito longa. Use até 4000 caracteres.")
    doc = await _get_owned_conversation(ctx, user, conversation_id)
    language_id = doc.get("languageId") or user.get("activeLanguageId") or "en"
    language = language_by_id(language_id) or {}
    level = user.get("currentLevel") or "A1"
    context = await build_student_context(ctx, user, language_id)

    reply_text = await ctx.ai.teacher_reply(
        user["id"],
        mode=doc.get("mode", "duvidas"),
        language_name=LANGUAGE_NAMES.get(language_id, language.get("name", language_id)),
        level=level,
        content=clean,
        context=context,
    )

    now = ctx.now_iso()
    user_message = {
        "id": new_id(),
        "role": "user",
        "content": clean,
        "createdAt": now,
    }
    assistant_message = {
        "id": new_id(),
        "role": "assistant",
        "content": reply_text,
        "createdAt": ctx.now_iso(),
    }
    messages = list(doc.get("messages") or [])
    messages.extend([user_message, assistant_message])
    doc["messages"] = messages[-60:]
    doc["updatedAt"] = assistant_message["createdAt"]
    payload = {k: v for k, v in doc.items() if k != "id"}
    await ctx.store.set("teacherConversations", conversation_id, payload)

    activity = await record_activity(
        ctx, user, base_xp=0, counters={"aiChats": 1}, language_id=language_id
    )
    return {
        "conversation": _public_conversation(doc),
        "userMessage": user_message,
        "reply": assistant_message,
        "xp": activity,
        "level": level_info(activity["totalXP"]),
        "remainingToday": await ctx.ai.remaining_quota(user["id"]),
    }
