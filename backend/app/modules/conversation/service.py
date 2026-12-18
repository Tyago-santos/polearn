from __future__ import annotations

from typing import Any

from app.content.languages import LANGUAGE_NAMES
from app.context import AppContext
from app.core.errors import BadRequestError, NotFoundError
from app.core.ids import new_id
from app.modules.gamification.service import level_info, record_activity
from app.modules.progress.service import record_results
from app.modules.users.service import language_by_id


def _public_scenario(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": doc["id"],
        "languageId": doc.get("languageId"),
        "level": doc.get("level"),
        "title": doc.get("title"),
        "emoji": doc.get("emoji"),
        "description": doc.get("description"),
        "aiRole": doc.get("aiRole"),
        "userRole": doc.get("userRole"),
        "goals": doc.get("goals") or [],
        "openingLine": doc.get("openingLine"),
        "keyPhrases": doc.get("keyPhrases") or [],
    }


def _public_session(doc: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": doc["id"],
        "scenarioId": doc.get("scenarioId"),
        "languageId": doc.get("languageId"),
        "title": doc.get("title"),
        "emoji": doc.get("emoji"),
        "level": doc.get("level"),
        "description": doc.get("description"),
        "aiRole": doc.get("aiRole"),
        "userRole": doc.get("userRole"),
        "goals": doc.get("goals") or [],
        "keyPhrases": doc.get("keyPhrases") or [],
        "openingLine": doc.get("openingLine"),
        "status": doc.get("status", "in_progress"),
        "startedAt": doc.get("startedAt"),
        "completedAt": doc.get("completedAt"),
        "messages": doc.get("messages") or [],
        "evaluation": doc.get("evaluation"),
        "earnedXP": int(doc.get("earnedXP", 0)),
    }


async def list_scenarios(
    ctx: AppContext,
    user: dict[str, Any],
    *,
    language_id: str | None = None,
    level: str | None = None,
) -> dict[str, Any]:
    lang_id = language_id or user.get("activeLanguageId")
    if not lang_id:
        raise BadRequestError("Selecione um idioma para continuar.", code="language_not_selected")
    docs = await ctx.store.query(
        "conversationScenarios", where=[("languageId", "==", lang_id)]
    )
    if level:
        filtered = [doc for doc in docs if doc.get("level") == level]
        docs = filtered or docs
    docs.sort(key=lambda doc: (doc.get("level", ""), doc.get("title", "")))
    language = language_by_id(lang_id) or {}
    sessions = await ctx.store.query(
        "conversationSessions", where=[("userId", "==", user["id"])]
    )
    completed_ids = {
        doc.get("scenarioId")
        for doc in sessions
        if doc.get("languageId") == lang_id and doc.get("status") == "completed"
    }
    scenarios = [
        {**_public_scenario(doc), "completed": doc["id"] in completed_ids} for doc in docs
    ]
    return {
        "language": {"id": lang_id, "name": LANGUAGE_NAMES.get(lang_id, language.get("name")), "flag": language.get("flag")},
        "level": user.get("currentLevel"),
        "scenarios": scenarios,
    }


async def create_session(
    ctx: AppContext, user: dict[str, Any], scenario_id: str
) -> dict[str, Any]:
    scenario = await ctx.store.get("conversationScenarios", scenario_id)
    if not scenario:
        raise NotFoundError("Cenário de conversação não encontrado.")
    now = ctx.now_iso()
    session_id = new_id()
    opening = scenario.get("openingLine") or "Hello! Let's start our conversation."
    doc = {
        "userId": user["id"],
        "scenarioId": scenario_id,
        "languageId": scenario.get("languageId"),
        "title": scenario.get("title"),
        "emoji": scenario.get("emoji"),
        "level": scenario.get("level"),
        "description": scenario.get("description"),
        "aiRole": scenario.get("aiRole"),
        "userRole": scenario.get("userRole"),
        "goals": scenario.get("goals") or [],
        "keyPhrases": scenario.get("keyPhrases") or [],
        "openingLine": opening,
        "status": "in_progress",
        "startedAt": now,
        "completedAt": None,
        "messages": [
            {"id": new_id(), "role": "assistant", "content": opening, "createdAt": now}
        ],
        "evaluation": None,
        "earnedXP": 0,
    }
    await ctx.store.set("conversationSessions", session_id, doc)
    return {"session": _public_session({**doc, "id": session_id})}


async def _get_owned_session(
    ctx: AppContext, user: dict[str, Any], session_id: str
) -> dict[str, Any]:
    doc = await ctx.store.get("conversationSessions", session_id)
    if not doc or doc.get("userId") != user["id"]:
        raise NotFoundError("Sessão de conversação não encontrada.")
    return doc


async def get_session(ctx: AppContext, user: dict[str, Any], session_id: str) -> dict[str, Any]:
    doc = await _get_owned_session(ctx, user, session_id)
    return {"session": _public_session(doc)}


async def list_sessions(
    ctx: AppContext, user: dict[str, Any], *, language_id: str | None = None
) -> list[dict[str, Any]]:
    docs = await ctx.store.query("conversationSessions", where=[("userId", "==", user["id"])])
    if language_id:
        docs = [doc for doc in docs if doc.get("languageId") == language_id]
    docs.sort(key=lambda doc: doc.get("startedAt") or "", reverse=True)
    result = []
    for doc in docs[:50]:
        public = _public_session(doc)
        public.pop("messages", None)
        public["messageCount"] = len(doc.get("messages") or [])
        public["overallScore"] = (doc.get("evaluation") or {}).get("overallScore")
        result.append(public)
    return result


async def delete_session(ctx: AppContext, user: dict[str, Any], session_id: str) -> dict[str, Any]:
    await _get_owned_session(ctx, user, session_id)
    await ctx.store.delete("conversationSessions", session_id)
    return {"deleted": True, "id": session_id}


async def send_message(
    ctx: AppContext, user: dict[str, Any], session_id: str, content: str
) -> dict[str, Any]:
    clean = content.strip()
    if not clean:
        raise BadRequestError("Escreva uma mensagem.")
    if len(clean) > 2000:
        raise BadRequestError("Mensagem muito longa. Use até 2000 caracteres.")
    doc = await _get_owned_session(ctx, user, session_id)
    if doc.get("status") == "completed":
        raise BadRequestError("Esta conversa já foi avaliada e finalizada.")
    language_id = doc.get("languageId") or user.get("activeLanguageId") or "en"
    language = language_by_id(language_id) or {}
    now = ctx.now_iso()
    user_message = {"id": new_id(), "role": "user", "content": clean, "createdAt": now}
    messages = list(doc.get("messages") or [])
    messages.append(user_message)
    scenario = {
        "title": doc.get("title"),
        "description": doc.get("description"),
        "aiRole": doc.get("aiRole"),
        "userRole": doc.get("userRole"),
        "goals": doc.get("goals") or [],
    }
    reply_text = await ctx.ai.conversation_reply(
        user["id"],
        scenario=scenario,
        level=doc.get("level") or user.get("currentLevel") or "A1",
        language_name=LANGUAGE_NAMES.get(language_id, language.get("name", language_id)),
        messages=messages,
    )
    assistant_message = {
        "id": new_id(),
        "role": "assistant",
        "content": reply_text,
        "createdAt": ctx.now_iso(),
    }
    messages.append(assistant_message)
    doc["messages"] = messages[-80:]
    doc["updatedAt"] = assistant_message["createdAt"]
    payload = {k: v for k, v in doc.items() if k != "id"}
    await ctx.store.set("conversationSessions", session_id, payload)
    return {
        "session": _public_session(doc),
        "userMessage": user_message,
        "reply": assistant_message,
    }


async def evaluate_session(
    ctx: AppContext, user: dict[str, Any], session_id: str
) -> dict[str, Any]:
    doc = await _get_owned_session(ctx, user, session_id)
    if doc.get("status") == "completed" and doc.get("evaluation"):
        return {
            "session": _public_session(doc),
            "evaluation": doc["evaluation"],
            "alreadyCompleted": True,
            "xp": None,
            "masteryChanges": [],
        }
    messages = list(doc.get("messages") or [])
    user_messages = [message for message in messages if message.get("role") == "user"]
    if not user_messages:
        raise BadRequestError("Envie ao menos uma mensagem antes de finalizar a conversa.")
    language_id = doc.get("languageId") or user.get("activeLanguageId") or "en"
    language = language_by_id(language_id) or {}
    scenario = {
        "title": doc.get("title"),
        "description": doc.get("description"),
        "aiRole": doc.get("aiRole"),
        "userRole": doc.get("userRole"),
        "goals": doc.get("goals") or [],
    }
    evaluation = await ctx.ai.evaluate_conversation(
        user["id"],
        scenario=scenario,
        level=doc.get("level") or user.get("currentLevel") or "A1",
        language_name=LANGUAGE_NAMES.get(language_id, language.get("name", language_id)),
        messages=messages,
    )
    evaluation_data = evaluation.model_dump()
    # Comunicação é avaliada separadamente da gramática: conta como acerto de domínio
    # quando o aluno consegue se comunicar mesmo com pequenos erros.
    communication_ok = evaluation.communicationScore >= 60 and evaluation.overallScore >= 55
    progress_result = await record_results(
        ctx,
        user["id"],
        language_id,
        [{"topic": "Conversação", "isCorrect": communication_ok}],
    )

    # Detalhamento por mensagem do aluno para revisão
    per_message: list[dict[str, Any]] = []
    grammar_errors = evaluation_data.get("grammarErrors") or []
    for message in user_messages:
        text = str(message.get("content", ""))
        related = [
            error
            for error in grammar_errors
            if error.get("original") and error["original"].lower() in text.lower()
        ]
        per_message.append(
            {
                "messageId": message.get("id"),
                "content": text,
                "grammarIssues": related,
            }
        )
    evaluation_data["perMessageFeedback"] = per_message

    activity = await record_activity(
        ctx,
        user,
        base_xp=ctx.settings.xp_conversation,
        counters={"conversations": 1},
        language_id=language_id,
    )
    completed_at = ctx.now_iso()
    doc["status"] = "completed"
    doc["completedAt"] = completed_at
    doc["evaluation"] = evaluation_data
    doc["earnedXP"] = activity["xpEarned"]
    payload = {k: v for k, v in doc.items() if k != "id"}
    await ctx.store.set("conversationSessions", session_id, payload)

    return {
        "session": _public_session(doc),
        "evaluation": evaluation_data,
        "alreadyCompleted": False,
        "xp": activity,
        "level": level_info(activity["totalXP"]),
        "masteryChanges": progress_result["changes"],
    }
