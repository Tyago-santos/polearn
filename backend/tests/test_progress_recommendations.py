from __future__ import annotations

from tests.conftest import answers_for_lesson, auth_headers, enroll


def test_dashboard_requires_selected_language(client):
    headers = auth_headers("sem-idioma-dash")
    response = client.get("/api/dashboard", headers=headers)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "language_not_selected"
    rec = client.get("/api/recommendations", headers=headers)
    assert rec.status_code == 400


def test_dashboard_for_new_student(client, headers):
    enroll(client, headers, "en", "A1")
    dashboard = client.get("/api/dashboard", headers=headers)
    assert dashboard.status_code == 200
    data = dashboard.json()
    assert data["language"]["id"] == "en"
    assert data["enrollment"]["currentLevel"] == "A1"
    assert data["nextLesson"]["id"] == "en-a1-introductions"
    assert data["progress"]["lessonsCompleted"] == 0
    assert data["progress"]["lessonsTotal"] == 8
    assert data["progress"]["averageMasteryPercent"] == 0
    assert data["dueVocabulary"] == 0
    recommendation_ids = {item["id"] for item in data["recommendations"]}
    assert "daily-goal" in recommendation_ids
    assert "next-lesson" in recommendation_ids
    # A recomendação de meta diária vem antes da próxima lição
    types = [item["type"] for item in data["recommendations"]]
    assert types.index("daily_goal") < types.index("lesson")

    recs = client.get("/api/recommendations", headers=headers).json()
    assert recs["languageId"] == "en"
    assert len(recs["recommendations"]) >= 2


def test_weak_topic_drives_dashboard_recommendation_and_progress(client, headers):
    enroll(client, headers, "en", "A2")
    started = client.post("/api/lessons/en-a2-simple-past/start", headers=headers).json()
    client.post(
        f"/api/sessions/{started['sessionId']}/submit",
        headers=headers,
        json={"answers": answers_for_lesson("en-a2-simple-past", correct=False)},
    )

    dashboard = client.get("/api/dashboard", headers=headers).json()
    first = dashboard["recommendations"][0]
    assert first["type"] == "weak_topic"
    assert "Simple Past" in first["title"]
    assert first["action"]["route"].startswith("/practice?topic=Simple%20Past")
    assert dashboard["progress"]["weakTopics"][0]["topic"] == "Simple Past"

    overview = client.get("/api/progress/overview", headers=headers).json()
    assert overview["language"]["name"] == "Inglês"
    assert overview["totals"]["sessions"] == 1
    assert overview["totals"]["studyDays"] == 1
    assert overview["weeklyActivity"][-1]["active"] is True
    assert overview["weeklyActivity"][-1]["sessions"] == 1
    assert len(overview["weeklyActivity"]) == 7
    assert overview["recentSessions"][0]["activityType"] == "lesson"
    assert overview["recentSessions"][0]["title"] == "Simple Past"
    assert len(overview["weeklyChallenges"]) == 4
    assert overview["achievements"]["total"] == 11

    history = client.get("/api/progress/history", headers=headers).json()
    assert history["total"] == 1
    assert history["items"][0]["lessonId"] == "en-a2-simple-past"
    assert history["hasMore"] is False

    mastery = client.get("/api/progress/mastery", headers=headers).json()
    assert mastery["topics"][0]["topic"] == "Simple Past"
    assert mastery["weakTopics"][0]["topic"] == "Simple Past"

    filtered = client.get(
        "/api/progress/history?activityType=practice", headers=headers
    ).json()
    assert filtered["total"] == 0


def test_recommendation_for_due_vocabulary(client, headers):
    enroll(client, headers, "en", "A1")
    saved = client.post(
        "/api/vocabulary/items", headers=headers, json={"vocabularyId": "en-hello"}
    )
    assert saved.status_code == 200

    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["dueVocabulary"] == 1
    types = [item["type"] for item in dashboard["recommendations"]]
    assert "vocabulary" in types
    vocab_rec = next(
        item for item in dashboard["recommendations"] if item["type"] == "vocabulary"
    )
    assert vocab_rec["action"]["route"] == "/vocabulary/review"


def test_praise_recommendation_after_good_performance(client, headers):
    enroll(client, headers, "en", "A1")
    started = client.post("/api/lessons/en-a1-introductions/start", headers=headers).json()
    client.post(
        f"/api/sessions/{started['sessionId']}/submit",
        headers=headers,
        json={"answers": answers_for_lesson("en-a1-introductions", correct=True)},
    )
    data = client.get("/api/dashboard", headers=headers).json()
    assert any(item["type"] == "praise" for item in data["recommendations"])
    assert data["progress"]["lessonsCompleted"] == 1
    assert data["progress"]["averageMasteryPercent"] >= 75
    assert data["continueAction"]["route"] == "/lessons/en-a1-introductions"
    assert data["recentActivities"][0]["activityType"] == "lesson"
