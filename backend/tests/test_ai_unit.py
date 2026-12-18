from __future__ import annotations

import json

import pytest

from app.ai.provider import GeminiProvider
from app.ai.schemas import (
    AdaptedReading,
    ConversationEvaluation,
    GeneratedExercise,
    WritingEvaluation,
)
from app.ai.service import AiService, parse_json, parse_model
from app.ai.stub import StubProvider
from app.config import Settings
from app.core.answers import check_answer, normalize_text, public_exercise
from app.core.errors import AiServiceError
from app.store.memory import MemoryStore


def test_answer_normalization_handles_accents_case_punctuation_and_spaces():
    assert normalize_text("  Olá,  MUNDO! ") == "ola mundo"
    assert normalize_text("I’m fine") == "i m fine"
    assert normalize_text(None) == ""
    assert normalize_text("café") == normalize_text("CAFE")


def test_check_answer_all_exercise_types():
    base = {"type": "multiple_choice", "options": ["go", "goes", "went"], "correctAnswer": "went"}
    assert check_answer(base, "went") is True
    assert check_answer(base, "WENT.") is True
    assert check_answer(base, 2) is True
    assert check_answer(base, 0) is False
    assert check_answer(base, None) is False
    assert check_answer(base, "") is False
    assert check_answer(base, True) is False

    fill = {
        "type": "fill_blank",
        "correctAnswer": "played",
        "acceptAnswers": ["did play", "used to play"],
    }
    assert check_answer(fill, "played") is True
    assert check_answer(fill, "  Played! ") is True
    assert check_answer(fill, "did play") is True
    assert check_answer(fill, "play") is False

    translate = {"type": "translate", "correctAnswer": "I studied English yesterday."}
    assert check_answer(translate, "i studied english yesterday") is True
    assert check_answer(translate, "I studied Spanish yesterday") is False

    drag = {"type": "drag_drop", "options": ["a", "b"], "correctAnswer": "a"}
    assert check_answer(drag, "a") is True
    assert check_answer(drag, "b") is False

    order = {"type": "order_words", "correctAnswer": ["She", "goes", "to", "school"]}
    assert check_answer(order, ["she", "goes", "to", "school"]) is True
    assert check_answer(order, "She goes to school.") is True
    assert check_answer(order, ["school", "to", "goes", "She"]) is False
    assert check_answer(order, []) is False

    matching = {
        "type": "matching",
        "correctAnswer": {"car": "carro", "house": "casa"},
        "pairs": [{"left": "car", "right": "carro"}, {"left": "house", "right": "casa"}],
    }
    assert check_answer(matching, {"car": "carro", "house": "casa"}) is True
    assert check_answer(matching, {"car": "CASA", "house": "carro"}) is False
    assert check_answer(matching, {"car": "carro"}) is False
    assert check_answer(matching, ["carro", "casa"]) is False
    assert check_answer({"type": "identify_error", "options": ["go", "goes"], "correctAnswer": "goes"}, "goes") is True


def test_public_exercise_strips_answers_and_shuffles_matching():
    exercise = {
        "id": "ex-1",
        "type": "matching",
        "question": "Relacione",
        "pairs": [
            {"left": "a", "right": "1"},
            {"left": "b", "right": "2"},
            {"left": "c", "right": "3"},
        ],
        "correctAnswer": {"a": "1", "b": "2", "c": "3"},
        "explanation": "segredo",
        "acceptAnswers": ["1"],
    }
    public = public_exercise(exercise)
    assert "correctAnswer" not in public
    assert "explanation" not in public
    assert "acceptAnswers" not in public
    assert [pair["left"] for pair in public["pairs"]] == ["a", "b", "c"]
    assert all("right" not in pair for pair in public["pairs"])
    assert sorted(public["options"]) == ["1", "2", "3"]
    # Shuffle é determinístico por id
    assert public_exercise(exercise) == public


def test_parse_json_handles_fences_and_embedded_json():
    assert parse_json('{"a": 1}') == {"a": 1}
    assert parse_json('```json\n[{"a": 1}]\n```') == [{"a": 1}]
    assert parse_json('Texto antes {"ok": true} texto depois') == {"ok": True}
    with pytest.raises(AiServiceError):
        parse_json("sem json aqui")
    with pytest.raises(AiServiceError):
        parse_json("texto {invalido} fim")


def test_ai_output_schemas_validation():
    conversation = parse_model(
        ConversationEvaluation,
        json.dumps(
            {
                "grammarScore": 80,
                "vocabularyScore": 70,
                "sentenceConstructionScore": 75,
                "communicationScore": 90,
                "overallScore": 79,
                "cefrEstimate": "A2",
                "strengths": ["Boa fluidez"],
                "grammarErrors": [],
                "communicationIssues": [],
                "suggestions": ["Continue"],
                "summary": "Bom trabalho",
            }
        ),
    )
    assert conversation.communicationScore == 90
    assert conversation.grammarErrors == []

    writing = parse_model(
        WritingEvaluation,
        json.dumps(
            {
                "grammarScore": 80,
                "vocabularyScore": 70,
                "spellingScore": 90,
                "structureScore": 75,
                "clarityScore": 85,
                "overallScore": 80,
                "correctedText": "She goes to school.",
                "corrections": [
                    {"original": "She go", "suggestion": "She goes", "explanation": "3rd person", "category": "grammar"}
                ],
                "suggestions": ["Pratique mais"],
                "summary": "Bom",
            }
        ),
    )
    assert writing.correctedText == "She goes to school."

    adapted = parse_model(
        AdaptedReading,
        json.dumps(
            {
                "title": "Novo título",
                "paragraphs": ["Parágrafo um."],
                "glossary": [{"word": "house", "translation": "casa"}],
                "summary": "Resumo",
            }
        ),
    )
    assert adapted.glossary[0].word == "house"

    with pytest.raises(AiServiceError):
        parse_model(ConversationEvaluation, '{"grammarScore": 80}')

    generated = GeneratedExercise(
        type="fill_blank",
        question="I ___ a student.",
        correctAnswer="am",
        acceptAnswers=["'m"],
        explanation="Verb to be",
        topic="Verbo to be",
        difficulty="easy",
    )
    assert generated.type == "fill_blank"
    with pytest.raises(ValueError):
        GeneratedExercise(type="multiple_choice", question="Q?", correctAnswer="A", options=["A"])


class FakeResponse:
    def __init__(self, status_code: int, payload: dict | None = None, text: str = "") -> None:
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text or json.dumps(self._payload)

    def json(self):
        return self._payload


class FakeAsyncClient:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = list(responses)
        self.calls: list[dict] = []

    async def post(self, url: str, json: dict, headers: dict):
        self.calls.append({"url": url, "json": json, "headers": headers})
        return self.responses.pop(0)


class FakeContext:
    def __init__(self, client: FakeAsyncClient) -> None:
        self._client = client

    async def __aenter__(self):
        return self._client

    async def __aexit__(self, exc_type, exc, tb):
        return False


@pytest.mark.asyncio
async def test_gemini_provider_rotates_keys_and_builds_request(monkeypatch):
    fake = FakeAsyncClient(
        [
            FakeResponse(429),
            FakeResponse(
                200,
                {
                    "candidates": [
                        {"content": {"parts": [{"text": '{"ok": true}'}]}}
                    ]
                },
            ),
        ]
    )
    monkeypatch.setattr("app.ai.provider.httpx_client", lambda timeout: FakeContext(fake))
    settings = Settings(
        _env_file=None,
        app_env="test",
        gemini_api_key="key-1",
        gemini_api_key_2="key-2",
        ai_provider="gemini",
        gemini_model="gemini-2.5-flash",
    )
    provider = GeminiProvider(settings)
    result = await provider.generate(
        task="x", system="sistema", prompt="pergunta", payload={}, json_response=True
    )
    assert result == '{"ok": true}'
    assert [call["headers"]["x-goog-api-key"] for call in fake.calls] == ["key-1", "key-2"]
    first = fake.calls[0]
    assert "gemini-2.5-flash:generateContent" in first["url"]
    assert first["json"]["systemInstruction"]["parts"][0]["text"] == "sistema"
    assert first["json"]["contents"][0]["parts"][0]["text"] == "pergunta"
    assert first["json"]["generationConfig"]["responseMimeType"] == "application/json"
    assert "GEMINI_API_KEY" not in first["json"]


@pytest.mark.asyncio
async def test_gemini_provider_failures_and_missing_key(monkeypatch):
    fake = FakeAsyncClient([FakeResponse(503), FakeResponse(403, text="forbidden")])
    monkeypatch.setattr("app.ai.provider.httpx_client", lambda timeout: FakeContext(fake))
    settings = Settings(
        _env_file=None,
        app_env="test",
        gemini_api_key="k1",
        gemini_api_key_2="k2",
        ai_provider="gemini",
    )
    provider = GeminiProvider(settings)
    with pytest.raises(AiServiceError):
        await provider.generate(
            task="x", system="s", prompt="p", payload={}, json_response=False
        )

    no_keys = Settings(
        _env_file=None, app_env="test", ai_provider="gemini", gemini_api_key=None, gemini_api_key_2=None
    )
    with pytest.raises(AiServiceError):
        await GeminiProvider(no_keys).generate(
            task="x", system="s", prompt="p", payload={}, json_response=False
        )

    empty = FakeAsyncClient([FakeResponse(200, {"candidates": []})])
    monkeypatch.setattr("app.ai.provider.httpx_client", lambda timeout: FakeContext(empty))
    with pytest.raises(AiServiceError):
        await GeminiProvider(settings).generate(
            task="x", system="s", prompt="p", payload={}, json_response=False
        )


@pytest.mark.asyncio
async def test_stub_provider_generation_validation_and_quota_consumption():
    settings = Settings(_env_file=None, app_env="test", ai_provider="stub", ai_daily_limit=5)
    store = MemoryStore()
    service = AiService(settings=settings, store=store, provider=StubProvider())
    assert service.is_stub is True
    assert service.provider_name == "stub"
    assert await service.remaining_quota("u1") == 5

    exercises = await service.generate_exercises(
        "u1",
        language_name="Inglês",
        level="A1",
        topic="Simple Past",
        count=3,
        types=["multiple_choice"],
        context={},
    )
    assert 1 <= len(exercises) <= 3
    assert all(ex.type in {"multiple_choice", "fill_blank", "translate", "order_words", "matching"} for ex in exercises)
    assert await service.remaining_quota("u1") == 4

    # Resposta inválida do provedor vira AiServiceError e não vaza exceção crua
    class BadProvider:
        name = "bad"

        async def generate(self, **kwargs):
            return json.dumps({"exercises": [{"type": "multiple_choice", "question": "Sem opções"}]})

    bad_service = AiService(settings=settings, store=store, provider=BadProvider())
    with pytest.raises(AiServiceError):
        await bad_service.generate_exercises(
            "u2",
            language_name="Inglês",
            level="A1",
            topic=None,
            count=2,
            types=[],
            context={},
        )

    # Quota
    await service.teacher_reply(
        "u1",
        mode="duvidas",
        language_name="Inglês",
        level="A1",
        content="Pergunta",
        context={},
    )
    assert await service.remaining_quota("u1") == 3
