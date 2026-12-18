from __future__ import annotations

from app.content.placement import PLACEMENT_TESTS
from tests.conftest import auth_headers, enroll


def test_health_is_public(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["env"] == "test"
    assert data["dataBackend"] == "memory"
    assert data["authMode"] == "dev"
    assert data["aiProvider"] == "stub"
    assert "GEMINI" not in response.text
    assert client.get("/health").status_code == 200
    assert client.get("/").status_code == 200


def test_me_requires_authentication(client):
    response = client.get("/api/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"

    bad = client.get("/api/me", headers={"Authorization": "Bearer token-invalido"})
    assert bad.status_code == 401

    bad_dev = client.get("/api/me", headers={"Authorization": "Bearer dev.nao-e-base64"})
    assert bad_dev.status_code == 401


def test_me_is_created_with_defaults_and_can_be_updated(client):
    headers = auth_headers("maria", name="Maria Silva")
    response = client.get("/api/me", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Maria Silva"
    assert data["email"] == "maria@test.dev"
    assert data["totalXP"] == 0
    assert data["currentStreak"] == 0
    assert data["dailyGoalXP"] == 50
    assert data["onboardingCompleted"] is False
    assert data["level"]["level"] == 1
    assert data["today"]["goalXP"] == 50
    assert data["today"]["xp"] == 0
    assert data["ai"]["provider"] == "stub"
    assert data["config"]["xp"]["exercise"] == 10

    updated = client.patch(
        "/api/me",
        headers=headers,
        json={"name": "Maria Souza", "dailyGoalXP": 80},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Maria Souza"
    assert updated.json()["dailyGoalXP"] == 80

    # Campos sensíveis/privilegiados não podem ser alterados pelo cliente
    forged = client.patch(
        "/api/me",
        headers=headers,
        json={"name": "Maria", "totalXP": 99999, "currentStreak": 99},
    )
    assert forged.status_code == 200
    assert forged.json()["totalXP"] == 0
    assert forged.json()["currentStreak"] == 0

    invalid = client.patch("/api/me", headers=headers, json={"dailyGoalXP": 5})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "validation_error"


def test_languages_and_enrollment(client, headers):
    languages = client.get("/api/languages", headers=headers)
    assert languages.status_code == 200
    items = languages.json()["languages"]
    assert {item["id"] for item in items} >= {"en", "es", "fr", "de", "zh", "ja", "ar"}
    assert all("enabled" in item for item in items)

    missing = client.post(
        "/api/me/languages", headers=headers, json={"languageId": "xx", "level": "A1"}
    )
    assert missing.status_code == 404

    invalid_level = client.post(
        "/api/me/languages", headers=headers, json={"languageId": "en", "level": "Z9"}
    )
    assert invalid_level.status_code == 422

    enroll(client, headers, "en", "A1")

    me = client.get("/api/me", headers=headers).json()
    assert me["activeLanguageId"] == "en"
    assert me["currentLevel"] == "A1"
    assert me["onboardingCompleted"] is True
    assert me["activeLanguage"]["name"] == "Inglês"
    assert len(me["languages"]) == 1

    mine = client.get("/api/me/languages", headers=headers).json()["languages"]
    assert mine[0]["languageId"] == "en"
    assert mine[0]["currentLevel"] == "A1"

    # Matrícula em segundo idioma e troca de idioma ativo
    enroll(client, headers, "es", "A1")
    switched = client.post(
        "/api/me/active-language", headers=headers, json={"languageId": "es"}
    )
    assert switched.status_code == 200
    assert switched.json()["activeLanguageId"] == "es"

    not_enrolled = client.post(
        "/api/me/active-language", headers=headers, json={"languageId": "fr"}
    )
    assert not_enrolled.status_code == 400

    level_update = client.patch(
        "/api/me/languages/es", headers=headers, json={"level": "A2", "targetLevel": "B1"}
    )
    assert level_update.status_code == 200
    es_lang = next(item for item in level_update.json()["languages"] if item["languageId"] == "es")
    assert es_lang["currentLevel"] == "A2"
    assert es_lang["targetLevel"] == "B1"


def test_placement_test_hides_answers_and_scores(client, headers):
    test = client.get("/api/placement/en", headers=headers).json()
    assert test["available"] is True
    assert len(test["questions"]) == 14
    for question in test["questions"]:
        assert set(question.keys()) == {"id", "question", "options"}
        assert "correctAnswer" not in question

    # Envia todas as respostas corretas -> nível C2
    all_correct = {
        q["id"]: q["correctAnswer"] for q in PLACEMENT_TESTS["en"]["questions"]
    }
    result = client.post("/api/placement/en", headers=headers, json={"answers": all_correct})
    assert result.status_code == 200
    data = result.json()
    assert data["score"] == 14
    assert data["recommendedLevel"] == "C2"
    assert len(data["corrections"]) == 14
    assert all(item["isCorrect"] for item in data["corrections"])

    # Envia apenas as 4 primeiras corretas (A1) e o restante errado -> A1
    basic = {
        q["id"]: q["correctAnswer"]
        for q in PLACEMENT_TESTS["en"]["questions"]
        if q["level"] == "A1"
    }
    low = client.post("/api/placement/en", headers=headers, json={"answers": basic}).json()
    assert low["score"] == 4
    assert low["recommendedLevel"] == "A2"
    assert low["answered"] == 4

    empty = client.post("/api/placement/en", headers=headers, json={"answers": {}})
    assert empty.status_code == 400

    unavailable = client.get("/api/placement/es", headers=headers).json()
    assert unavailable["available"] is False
    assert unavailable["questions"] == []


def test_validation_error_envelope(client, headers):
    response = client.post("/api/placement/en", headers=headers, json={"answers": "invalido"})
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["details"][0]["field"] == "body.answers"
