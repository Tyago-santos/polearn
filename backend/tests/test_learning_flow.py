from __future__ import annotations

from app.content.exercises import EXERCISES
from tests.conftest import (
    answers_for_exercises,
    answers_for_lesson,
    auth_headers,
    enroll,
)


def test_lessons_listing_and_public_content_protection(client, headers):
    enroll(client, headers, "en", "A1")

    listing = client.get("/api/lessons", headers=headers)
    assert listing.status_code == 200
    data = listing.json()
    assert data["language"]["id"] == "en"
    assert data["totalLessons"] == 15
    levels = {item["level"]: item for item in data["levels"]}
    assert levels["A1"]["total"] == 8
    assert levels["A2"]["total"] == 3
    assert levels["B1"]["total"] == 2
    assert levels["B2"]["total"] == 2
    assert all("content" not in lesson for lesson in data["lessons"])

    a1 = client.get("/api/lessons?level=A1", headers=headers).json()
    assert a1["totalLessons"] == 8
    first = a1["lessons"][0]
    assert first["id"] == "en-a1-introductions"
    assert first["completed"] is False
    assert first["exerciseCount"] == 4

    detail = client.get("/api/lessons/en-a1-introductions", headers=headers)
    assert detail.status_code == 200
    lesson = detail.json()
    assert lesson["lesson"]["title"] == "Apresentações pessoais"
    content = lesson["lesson"]["content"]
    for field in ("introduction", "explanation", "examples", "summary"):
        assert content[field], f"campo {field} ausente no conteúdo da lição"
    assert len(content["examples"]) >= 2
    assert len(lesson["exercises"]) == 4
    for exercise in lesson["exercises"]:
        assert "correctAnswer" not in exercise
        assert "acceptAnswers" not in exercise
        assert "explanation" not in exercise
        assert "question" in exercise
        if exercise["type"] in {"multiple_choice", "identify_error", "order_words", "drag_drop", "matching"}:
            assert "options" in exercise

    matching = client.get("/api/lessons/en-a1-colors", headers=headers).json()["exercises"]
    match_ex = next(item for item in matching if item["type"] == "matching")
    assert match_ex["options"] and len(match_ex["pairs"]) == 4
    assert all(set(pair.keys()) == {"left"} for pair in match_ex["pairs"])
    assert all("correctAnswer" not in item for item in matching)

    missing = client.get("/api/lessons/nao-existe", headers=headers)
    assert missing.status_code == 404


def test_lesson_requires_language_selection(client):
    headers = auth_headers("sem-idioma")
    response = client.get("/api/lessons", headers=headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "language_not_selected"


def test_complete_lesson_awards_xp_mastery_and_achievements(client, headers):
    enroll(client, headers, "en", "A1")

    start = client.post("/api/lessons/en-a1-introductions/start", headers=headers)
    assert start.status_code == 200
    started = start.json()
    session_id = started["sessionId"]
    assert started["totalQuestions"] == 4
    assert all("correctAnswer" not in ex for ex in started["exercises"])

    # Não é possível finalizar sem responder nada
    empty = client.post(f"/api/sessions/{session_id}/submit", headers=headers, json={"answers": []})
    assert empty.status_code == 400

    submit = client.post(
        f"/api/sessions/{session_id}/submit",
        headers=headers,
        json={"answers": answers_for_lesson("en-a1-introductions", correct=True)},
    )
    assert submit.status_code == 200, submit.text
    result = submit.json()
    assert result["total"] == 4
    assert result["correct"] == 4
    assert result["scorePercent"] == 100
    assert all(item["isCorrect"] for item in result["corrections"])
    # 4 acertos * 10 + 30 da lição = 70; meta diária +50; conquista primeira lição +20
    assert result["xp"]["baseXP"] == 70
    assert result["xp"]["dailyGoalCompleted"] is True
    assert result["xp"]["xpEarned"] == 140
    assert result["xp"]["totalXP"] == 140
    assert result["xp"]["level"] == 2
    assert result["xp"]["leveledUp"] is True
    assert result["xp"]["streak"] == 1
    achievement_ids = {item["id"] for item in result["xp"]["newAchievements"]}
    assert "first-lesson" in achievement_ids
    assert result["lessonProgress"]["completed"] is True
    assert result["lessonProgress"]["bestScore"] == 100
    # Domínio: 0.5 -> 0.6 -> 0.68 -> 0.744 -> 0.7952 (~80%)
    change = result["masteryChanges"][0]
    assert change["topic"] == "Apresentações pessoais"
    assert change["after"] == 80
    assert change["delta"] > 0
    assert all(item["isCorrect"] for item in result["masteryChanges"])

    # Reenviar a mesma sessão não duplica XP
    duplicate = client.post(
        f"/api/sessions/{session_id}/submit",
        headers=headers,
        json={"answers": answers_for_lesson("en-a1-introductions", correct=True)},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "session_already_completed"

    # Segunda tentativa em nova sessão: meta diária e conquista não são pagas novamente
    second = client.post("/api/lessons/en-a1-introductions/start", headers=headers).json()
    second_submit = client.post(
        f"/api/sessions/{second['sessionId']}/submit",
        headers=headers,
        json={"answers": answers_for_lesson("en-a1-introductions", correct=True)},
    ).json()
    assert second_submit["xp"]["baseXP"] == 70
    assert second_submit["xp"]["dailyGoalCompleted"] is False
    assert second_submit["xp"]["newAchievements"] == []
    assert second_submit["xp"]["xpEarned"] == 70
    assert second_submit["xp"]["totalXP"] == 210

    me = client.get("/api/me", headers=headers).json()
    assert me["totalXP"] == 210
    assert me["currentStreak"] == 1
    assert me["today"]["xp"] == 210
    assert me["today"]["completed"] is True
    assert me["stats"]["lessonsCompleted"] == 1
    assert me["stats"]["exercisesAnswered"] == 8

    detail = client.get("/api/lessons/en-a1-introductions", headers=headers).json()
    assert detail["progress"]["completed"] is True
    assert detail["progress"]["bestScore"] == 100
    assert detail["progress"]["attempts"] == 2


def test_wrong_answers_do_not_award_xp_and_reduce_mastery(client, headers):
    enroll(client, headers, "en", "A2")
    start = client.post("/api/lessons/en-a2-simple-past/start", headers=headers)
    assert start.status_code == 200
    lesson_count = start.json()["totalQuestions"]
    assert lesson_count == 5

    submit = client.post(
        f"/api/sessions/{start.json()['sessionId']}/submit",
        headers=headers,
        json={"answers": answers_for_lesson("en-a2-simple-past", correct=False)},
    )
    assert submit.status_code == 200
    result = submit.json()
    assert result["correct"] == 0
    assert result["scorePercent"] == 0
    assert result["xp"]["xpEarned"] == 0
    assert result["xp"]["totalXP"] == 0
    assert result["xp"]["newAchievements"] == []
    assert result["lessonProgress"]["completed"] is False
    # 0.5 * 0.75^5 = 0.1187 -> 12%
    change = result["masteryChanges"][0]
    assert change["topic"] == "Simple Past"
    assert change["after"] == 12
    assert change["delta"] < 0

    progress = client.get("/api/progress/overview", headers=headers).json()
    assert progress["totals"]["answers"] == 5
    assert progress["totals"]["correct"] == 0
    assert progress["totals"]["completedLessons"] == 0
    simple_past = next(item for item in progress["mastery"] if item["topic"] == "Simple Past")
    assert simple_past["masteryPercent"] == 12
    assert simple_past["incorrect"] == 5
    assert any(item["topic"] == "Simple Past" for item in progress["weakTopics"])
    assert progress["recurringErrors"][0]["topic"] == "Simple Past"
    assert len(progress["recentMistakes"]) == 5
    assert progress["recentMistakes"][0]["correctAnswer"] is not None


def test_partial_answers_and_mixed_result(client, headers):
    enroll(client, headers, "en", "A1")
    started = client.post("/api/lessons/en-a1-introductions/start", headers=headers).json()
    all_answers = answers_for_lesson("en-a1-introductions", correct=True)
    mixed = [all_answers[0], all_answers[1]]  # 2 corretas, 2 em branco
    submit = client.post(
        f"/api/sessions/{started['sessionId']}/submit",
        headers=headers,
        json={"answers": mixed, "durationSeconds": 90},
    )
    assert submit.status_code == 200
    result = submit.json()
    assert result["total"] == 4
    assert result["correct"] == 2
    assert result["incorrect"] == 2
    assert result["scorePercent"] == 50
    assert result["xp"]["baseXP"] == 2 * 10 + 30
    assert result["session"]["earnedXP"] == result["xp"]["xpEarned"]
    assert result["session"]["scorePercent"] == 50


def test_practice_generation_uses_bank_in_stub_mode_and_keeps_answers_private(client, headers):
    enroll(client, headers, "en", "A2")
    response = client.post(
        "/api/practice/generate",
        headers=headers,
        json={"topic": "Simple Past", "count": 5, "level": "A2"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "bank"
    assert len(data["exercises"]) == 5
    assert len({item["id"] for item in data["exercises"]}) == 5
    for exercise in data["exercises"]:
        assert "correctAnswer" not in exercise
        assert "explanation" not in exercise

    # Os exercícios da prática devem ser do tópico escolhido
    source_questions = {
        item["question"] for item in EXERCISES if item["topic"] == "Simple Past"
    }
    assert all(item["question"] in source_questions for item in data["exercises"])

    # Respostas ficam em coleção privada da sessão, nunca no payload público
    parsed = client.app.state.ctx
    assert parsed is not None

    submit = client.post(
        f"/api/sessions/{data['sessionId']}/submit",
        headers=headers,
        json={"answers": answers_for_exercises(data["exercises"], correct=True)},
    )
    assert submit.status_code == 200, submit.text
    result = submit.json()
    assert result["activityType"] == "practice"
    assert result["correct"] == 5
    assert result["xp"]["baseXP"] == 50
    assert result["xp"]["dailyGoalCompleted"] is True
    # 50 base + 50 meta diária = 100 (sem bônus de lição)
    assert result["xp"]["xpEarned"] == 100
    assert result["lessonProgress"] is None


def test_practice_for_other_language_and_invalid_input(client, headers):
    enroll(client, headers, "es", "A1")
    response = client.post(
        "/api/practice/generate", headers=headers, json={"count": 3, "level": "A1"}
    )
    assert response.status_code == 200
    data = response.json()
    assert 1 <= len(data["exercises"]) <= 3

    too_many = client.post("/api/practice/generate", headers=headers, json={"count": 50})
    assert too_many.status_code == 422

    invalid_level = client.post(
        "/api/practice/generate", headers=headers, json={"level": "Z9"}
    )
    assert invalid_level.status_code == 422

    wrong_type = client.post(
        "/api/practice/generate", headers=headers, json={"types": ["inexistente"]}
    )
    assert wrong_type.status_code == 422
