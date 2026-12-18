from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.ai.prompts import (
    conversation_evaluation_prompt,
    conversation_system_prompt,
    conversation_transcript_prompt,
    generate_exercises_prompt,
    reading_adapt_prompt,
    teacher_system_prompt,
    teacher_user_prompt,
    writing_evaluation_prompt,
)
from app.ai.provider import AiProvider, GeminiProvider
from app.ai.schemas import (
    AdaptedReading,
    ConversationEvaluation,
    GeneratedExercise,
    WritingEvaluation,
    exercise_list_from_json,
)
from app.ai.stub import StubProvider
from app.config import Settings
from app.core.errors import AiQuotaExceededError, AiServiceError
from app.core.time import date_key, to_iso, utcnow
from app.store.base import Store

T = TypeVar("T", bound=BaseModel)


@dataclass
class AiService:
    settings: Settings
    store: Store
    provider: AiProvider

    @classmethod
    def build(cls, settings: Settings, store: Store, provider: AiProvider | None = None) -> AiService:
        if provider is not None:
            return cls(settings=settings, store=store, provider=provider)
        if settings.ai_provider == "gemini" and settings.gemini_api_keys:
            return cls(settings=settings, store=store, provider=GeminiProvider(settings))
        return cls(settings=settings, store=store, provider=StubProvider())

    @property
    def provider_name(self) -> str:
        return self.provider.name

    @property
    def is_stub(self) -> bool:
        return self.provider.name == "stub"

    # ---------------------------------------------------------------- quota
    async def remaining_quota(self, user_id: str) -> int:
        day = date_key(utcnow(), self.settings.timezone)
        doc = await self.store.get("aiUsage", f"{user_id}_{day}")
        used = int(doc.get("count", 0)) if doc else 0
        return max(0, self.settings.ai_daily_limit - used)

    async def _consume_quota(self, user_id: str) -> None:
        day = date_key(utcnow(), self.settings.timezone)
        doc_id = f"{user_id}_{day}"
        doc = await self.store.get("aiUsage", doc_id)
        used = int(doc.get("count", 0)) if doc else 0
        if used >= self.settings.ai_daily_limit:
            raise AiQuotaExceededError(
                "Você atingiu o limite diário de uso do Professor IA. Tente novamente amanhã.",
                details={"limit": self.settings.ai_daily_limit},
            )
        await self.store.set(
            "aiUsage",
            doc_id,
            {
                "userId": user_id,
                "date": day,
                "count": used + 1,
                "updatedAt": to_iso(utcnow()),
            },
        )

    async def _generate(
        self,
        *,
        user_id: str,
        task: str,
        system: str,
        prompt: str,
        payload: dict[str, Any],
        json_response: bool,
    ) -> str:
        await self._consume_quota(user_id)
        try:
            return await self.provider.generate(
                task=task,
                system=system,
                prompt=prompt,
                payload=payload,
                json_response=json_response,
            )
        except AiServiceError:
            raise
        except Exception as exc:  # pragma: no cover - proteção extra
            raise AiServiceError("Erro inesperado ao consultar o serviço de IA.", details=str(exc)) from exc

    # ---------------------------------------------------------------- teacher
    async def teacher_reply(
        self,
        user_id: str,
        *,
        mode: str,
        language_name: str,
        level: str,
        content: str,
        context: dict[str, Any],
    ) -> str:
        system = teacher_system_prompt(mode, language_name, level)
        prompt = teacher_user_prompt(content, context)
        raw = await self._generate(
            user_id=user_id,
            task="teacher_reply",
            system=system,
            prompt=prompt,
            payload={
                "mode": mode,
                "languageName": language_name,
                "level": level,
                "content": content,
                "weakTopics": context.get("weakTopics") or [],
            },
            json_response=False,
        )
        text = raw.strip()
        if not text:
            raise AiServiceError("A IA retornou uma resposta vazia.")
        return text

    # ----------------------------------------------------------- conversation
    async def conversation_reply(
        self,
        user_id: str,
        *,
        scenario: dict[str, Any],
        level: str,
        language_name: str,
        messages: list[dict[str, Any]],
    ) -> str:
        system = conversation_system_prompt(scenario, level, language_name)
        prompt = conversation_transcript_prompt(messages)
        raw = await self._generate(
            user_id=user_id,
            task="conversation_reply",
            system=system,
            prompt=prompt,
            payload={"scenario": scenario, "level": level, "messages": messages},
            json_response=False,
        )
        text = raw.strip()
        if not text:
            raise AiServiceError("A IA retornou uma resposta vazia.")
        return text

    async def evaluate_conversation(
        self,
        user_id: str,
        *,
        scenario: dict[str, Any],
        level: str,
        language_name: str,
        messages: list[dict[str, Any]],
    ) -> ConversationEvaluation:
        prompt = conversation_evaluation_prompt(scenario, level, language_name, messages)
        raw = await self._generate(
            user_id=user_id,
            task="conversation_evaluate",
            system="Você é um avaliador pedagógico de idiomas. Responda somente JSON válido.",
            prompt=prompt,
            payload={"scenario": scenario, "level": level, "messages": messages},
            json_response=True,
        )
        return parse_model(ConversationEvaluation, raw)

    # ---------------------------------------------------------------- writing
    async def evaluate_writing(
        self,
        user_id: str,
        *,
        prompt_text: str,
        level: str,
        language_name: str,
        content: str,
    ) -> WritingEvaluation:
        prompt = writing_evaluation_prompt(prompt_text, level, language_name, content)
        raw = await self._generate(
            user_id=user_id,
            task="writing_evaluate",
            system="Você é um professor de idiomas que avalia redações. Responda somente JSON válido.",
            prompt=prompt,
            payload={"content": content, "level": level},
            json_response=True,
        )
        return parse_model(WritingEvaluation, raw)

    # -------------------------------------------------------------- exercises
    async def generate_exercises(
        self,
        user_id: str,
        *,
        language_name: str,
        level: str,
        topic: str | None,
        count: int,
        types: list[str],
        context: dict[str, Any],
    ) -> list[GeneratedExercise]:
        prompt = generate_exercises_prompt(
            language_name=language_name,
            level=level,
            topic=topic,
            count=count,
            types=types,
            context=context,
        )
        raw = await self._generate(
            user_id=user_id,
            task="generate_exercises",
            system=(
                "Você é um designer instrucional de idiomas. Gere exercícios claros, corretos e "
                "pedagogicamente úteis. Responda somente JSON válido."
            ),
            prompt=prompt,
            payload={"topic": topic, "level": level, "count": count, "types": types},
            json_response=True,
        )
        data = parse_json(raw)
        try:
            exercises = exercise_list_from_json(data).exercises
        except (ValidationError, ValueError) as exc:
            raise AiServiceError("A IA gerou exercícios em formato inválido.", details=str(exc)) from exc
        return exercises[:count]

    # ---------------------------------------------------------------- reading
    async def adapt_reading(
        self,
        user_id: str,
        *,
        level: str,
        language_name: str,
        title: str,
        paragraphs: list[str],
        glossary: list[dict[str, Any]],
    ) -> AdaptedReading:
        prompt = reading_adapt_prompt(
            level=level,
            language_name=language_name,
            title=title,
            paragraphs=paragraphs,
            glossary=glossary,
        )
        raw = await self._generate(
            user_id=user_id,
            task="adapt_reading",
            system="Você adapta textos didáticos de idiomas. Responda somente JSON válido.",
            prompt=prompt,
            payload={
                "level": level,
                "languageName": language_name,
                "title": title,
                "paragraphs": paragraphs,
                "glossary": glossary,
            },
            json_response=True,
        )
        return parse_model(AdaptedReading, raw)


def _strip_code_fence(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def parse_json(text: str) -> Any:
    cleaned = _strip_code_fence(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    starts = [i for i in (cleaned.find("{"), cleaned.find("[")) if i != -1]
    if not starts:
        raise AiServiceError("A IA não retornou um JSON válido.")
    start = min(starts)
    end = max(cleaned.rfind("}"), cleaned.rfind("]"))
    if end <= start:
        raise AiServiceError("A IA não retornou um JSON válido.")
    try:
        return json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise AiServiceError("A IA não retornou um JSON válido.", details=str(exc)) from exc


def parse_model[T: BaseModel](model: type[T], text: str) -> T:
    data = parse_json(text)
    if not isinstance(data, dict):
        raise AiServiceError("A IA retornou um objeto em formato inesperado.")
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise AiServiceError("A resposta da IA não seguiu o formato esperado.", details=str(exc)) from exc
