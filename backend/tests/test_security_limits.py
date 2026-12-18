from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings
from app.main import create_app
from tests.conftest import answers_for_lesson, auth_headers, enroll


def test_answer_keys_never_exposed_in_any_endpoint(client, headers):
    enroll(client, headers, "en", "A1")
    secret_keys = {"correctAnswer", "acceptAnswers", "explanation"}

    def walk(value, path="root"):
        if path.endswith(".lesson.content"):
            return
        if isinstance(value, dict):
            leaked = secret_keys.intersection(value.keys())
            assert not leaked, f"chaves vazando em {path}: {leaked}"
            for key, child in value.items():
                walk(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{path}[{index}]")

    paths = [
        "/api/lessons",
        "/api/lessons/en-a1-introductions",
        "/api/lessons/en-a1-colors",
        "/api/placement/en",
        "/api/reading",
        "/api/reading/en-a1-my-family",
        "/api/listening",
        "/api/listening/en-a1-coffee-shop",
        "/api/vocabulary",
        "/api/gamification/summary",
        "/api/teacher/modes",
        "/api/conversation/scenarios",
    ]
    for path in paths:
        response = client.get(path, headers=headers)
        assert response.status_code == 200, path
        walk(response.json(), path)

    started = client.post("/api/lessons/en-a1-introductions/start", headers=headers).json()
    walk(started, "start")
    practice = client.post(
        "/api/practice/generate", headers=headers, json={"topic": "Simple Past", "count": 4}
    )
    assert practice.status_code == 200
    walk(practice.json(), "practice")


def test_privileged_xp_fields_cannot_be_forged_in_requests(client, headers):
    forged = client.post(
        "/api/me/languages",
        headers=headers,
        json={
            "languageId": "en",
            "level": "A1",
            "totalXP": 999999,
            "currentStreak": 365,
            "dailyGoalXP": 1,
            "xp": 99999,
        },
    )
    assert forged.status_code == 200
    me = client.get("/api/me", headers=headers).json()
    assert me["totalXP"] == 0
    assert me["currentStreak"] == 0
    assert me["dailyGoalXP"] == 50

    started = client.post("/api/lessons/en-a1-introductions/start", headers=headers).json()
    submit = client.post(
        f"/api/sessions/{started['sessionId']}/submit",
        headers=headers,
        json={
            "answers": answers_for_lesson("en-a1-introductions", correct=True),
            "xpEarned": 999999,
            "totalXP": 999999,
            "correct": 999,
        },
    )
    assert submit.status_code == 200
    result = submit.json()
    assert result["xp"]["totalXP"] == 140
    assert result["correct"] == 4

    # Respostas com campos extras/forjados são ignoradas; apenas o valor de answer é avaliado
    started2 = client.post("/api/lessons/en-a1-introductions/start", headers=headers).json()
    forged_answers = [
        {"exerciseId": item["exerciseId"], "answer": "errado", "isCorrect": True}
        for item in answers_for_lesson("en-a1-introductions", correct=False)
    ]
    submit2 = client.post(
        f"/api/sessions/{started2['sessionId']}/submit",
        headers=headers,
        json={"answers": forged_answers},
    ).json()
    assert submit2["correct"] == 0
    assert submit2["xp"]["xpEarned"] == 0
    assert client.get("/api/me", headers=headers).json()["totalXP"] == 140


def test_session_and_conversation_ownership_is_enforced(client, headers):
    enroll(client, headers, "en", "A1")
    other = auth_headers("intruso")
    enroll(client, other, "en", "A1")

    started = client.post("/api/lessons/en-a1-introductions/start", headers=headers).json()
    # Outro usuário não consegue enviar a sessão
    attack = client.post(
        f"/api/sessions/{started['sessionId']}/submit",
        headers=other,
        json={"answers": answers_for_lesson("en-a1-introductions", correct=True)},
    )
    assert attack.status_code == 404

    teacher_conv = client.post(
        "/api/teacher/conversations", headers=headers, json={"mode": "duvidas"}
    ).json()["conversation"]
    assert client.get(f"/api/teacher/conversations/{teacher_conv['id']}", headers=other).status_code == 404

    conv_sess = client.post(
        "/api/conversation/sessions", headers=headers, json={"scenarioId": "en-a1-restaurant"}
    ).json()["session"]
    assert client.get(f"/api/conversation/sessions/{conv_sess['id']}", headers=other).status_code == 404
    assert (
        client.post(f"/api/conversation/sessions/{conv_sess['id']}/evaluate", headers=other).status_code
        == 404
    )

    # Ranking não expõe e-mails nem campos internos
    ranking = client.get("/api/ranking", headers=other)
    assert ranking.status_code == 200
    assert "@test.dev" not in ranking.text


def test_ai_quota_is_enforced_per_user():
    settings = Settings(
        _env_file=None,
        app_env="test",
        data_backend="memory",
        auth_mode="dev",
        ai_provider="stub",
        seed_on_start=True,
        ai_daily_limit=2,
        log_level="WARNING",
    )
    app = create_app(settings)
    with TestClient(app) as client:
        a = auth_headers("quota-a")
        b = auth_headers("quota-b")
        enroll(client, a, "en", "A1")
        enroll(client, b, "en", "A1")
        conv = client.post(
            "/api/teacher/conversations", headers=a, json={"mode": "duvidas"}
        ).json()["conversation"]
        first = client.post(
            f"/api/teacher/conversations/{conv['id']}/messages",
            headers=a,
            json={"content": "O que é Simple Present?"},
        )
        assert first.status_code == 200
        assert first.json()["remainingToday"] == 1
        second = client.post(
            f"/api/teacher/conversations/{conv['id']}/messages",
            headers=a,
            json={"content": "E o Simple Past?"},
        )
        assert second.status_code == 200
        assert second.json()["remainingToday"] == 0
        blocked = client.post(
            f"/api/teacher/conversations/{conv['id']}/messages",
            headers=a,
            json={"content": "Mais uma pergunta"},
        )
        assert blocked.status_code == 429
        assert blocked.json()["error"]["code"] == "ai_quota_exceeded"
        assert blocked.json()["error"]["details"]["limit"] == 2

        # Cota é por usuário: outro usuário ainda pode usar a IA
        conv_b = client.post(
            "/api/teacher/conversations", headers=b, json={"mode": "duvidas"}
        ).json()["conversation"]
        allowed = client.post(
            f"/api/teacher/conversations/{conv_b['id']}/messages",
            headers=b,
            json={"content": "Olá professor"},
        )
        assert allowed.status_code == 200
        assert allowed.json()["remainingToday"] == 1


def test_validation_and_not_found_error_envelopes(client, headers):
    not_found = client.get("/api/lessons/inexistente", headers=headers)
    assert not_found.status_code == 404
    assert not_found.json()["error"]["code"] == "not_found"

    invalid_json = client.post(
        "/api/me/languages",
        headers=headers,
        content="{invalido",
        headers_extra=None if False else None,
    ) if False else client.post(
        "/api/me/languages",
        headers={**headers, "Content-Type": "application/json"},
        content="{invalido",
    )
    assert invalid_json.status_code == 422
    assert invalid_json.json()["error"]["code"] == "validation_error"

    unknown_route = client.get("/api/rota-inexistente", headers=headers)
    assert unknown_route.status_code == 404
    assert unknown_route.json()["error"]["code"] == "not_found"

    # Respostas incluem cabeçalhos básicos de segurança
    health = client.get("/api/health")
    assert health.headers["X-Content-Type-Options"] == "nosniff"
    assert health.headers["X-Frame-Options"] == "DENY"
    assert health.headers["Referrer-Policy"] == "no-referrer"


def test_production_settings_enforce_security_defaults():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production")

    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", gemini_api_key="key", data_backend="memory")

    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", gemini_api_key="key", auth_mode="dev")

    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", gemini_api_key="key", ai_provider="stub")

    ok = Settings(_env_file=None, app_env="production", gemini_api_key="key")
    assert ok.data_backend == "firestore"
    assert ok.auth_mode == "firebase"
    assert ok.ai_provider == "gemini"
    assert ok.seed_on_start is False
    assert ok.gemini_api_keys == ["key"]


def test_dev_settings_resolve_safely():
    dev = Settings(_env_file=None, app_env="development", gemini_api_key=None)
    assert dev.data_backend == "memory"
    assert dev.auth_mode == "dev"
    assert dev.ai_provider == "stub"
    assert dev.seed_on_start is True

    with_key = Settings(_env_file=None, app_env="development", gemini_api_key="k1", gemini_api_key_2="k2")
    assert with_key.ai_provider == "gemini"
    assert with_key.gemini_api_keys == ["k1", "k2"]
    assert Settings(_env_file=None, app_env="development", gemini_api_key="k1", gemini_api_key_2="k1").gemini_api_keys == ["k1"]
