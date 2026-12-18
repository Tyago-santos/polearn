from __future__ import annotations

from app.content.listening import LISTENING_ITEMS
from app.content.reading import READING_TEXTS
from app.content.writing import WRITING_PROMPTS
from tests.conftest import enroll

TEXTS = {item["id"]: item for item in READING_TEXTS}
LISTENING = {item["id"]: item for item in LISTENING_ITEMS}
PROMPTS = {item["id"]: item for item in WRITING_PROMPTS}


def test_reading_listing_detail_adapt_and_submit(client, headers):
    enroll(client, headers, "en", "A1")
    listing = client.get("/api/reading", headers=headers).json()
    assert listing["language"]["id"] == "en"
    assert {item["id"] for item in listing["texts"]} == {
        "en-a1-my-family",
        "en-a2-market-day",
        "en-b1-small-habits",
    }
    assert listing["availableLevels"] == ["A1", "A2", "B1"]
    assert all(item["completed"] is False for item in listing["texts"])

    b1 = client.get("/api/reading?level=B1", headers=headers).json()
    assert [item["id"] for item in b1["texts"]] == ["en-b1-small-habits"]

    detail = client.get("/api/reading/en-a1-my-family", headers=headers).json()
    text = detail["text"]
    assert text["title"] == TEXTS["en-a1-my-family"]["title"]
    assert len(text["paragraphs"]) >= 2
    assert text["glossary"]
    assert len(detail["questions"]) == 4
    for question in detail["questions"]:
        assert set(question.keys()) == {"id", "question", "options"}
        assert "correctAnswer" not in question
    assert detail["xp"] == {"perCorrect": 10, "completionBonus": 20}
    assert client.get("/api/reading/nao-existe", headers=headers).status_code == 404

    # Adaptação em modo stub (sem consumir IA) informa claramente o modo demonstração
    adapted = client.post(
        "/api/reading/en-a1-my-family/adapt", headers=headers, json={"level": "B1"}
    ).json()
    assert adapted["adapted"] is False
    assert adapted["level"] == "B1"
    assert adapted["originalLevel"] == "A1"
    assert "GEMINI_API_KEY" in adapted["warning"]
    assert len(adapted["paragraphs"]) == len(text["paragraphs"])

    # Envia 1 correta, 1 errada e deixa 2 em branco
    source_questions = TEXTS["en-a1-my-family"]["questions"]
    answers = {
        source_questions[0]["id"]: source_questions[0]["correctAnswer"],
        source_questions[1]["id"]: next(
            option
            for option in source_questions[1]["options"]
            if option != source_questions[1]["correctAnswer"]
        ),
    }
    submitted = client.post(
        "/api/reading/en-a1-my-family/submit", headers=headers, json={"answers": answers}
    )
    assert submitted.status_code == 200, submitted.text
    result = submitted.json()
    assert result["total"] == 4
    assert result["answered"] == 2
    assert result["correct"] == 1
    assert result["incorrect"] == 3
    assert result["scorePercent"] == 25
    assert len(result["corrections"]) == 4
    assert result["corrections"][0]["isCorrect"] is True
    assert result["corrections"][1]["isCorrect"] is False
    assert result["corrections"][1]["correctAnswer"]
    assert result["corrections"][1]["explanation"]
    assert result["xp"]["baseXP"] == 1 * 10 + 20
    assert result["xp"]["xpEarned"] == 30
    assert result["xp"]["totalXP"] == 30
    assert result["progress"]["completed"] is True
    assert result["progress"]["bestScore"] == 25
    assert result["masteryChanges"][0]["topic"] == "Leitura e interpretação"
    assert result["masteryChanges"][0]["before"] == 50
    assert result["masteryChanges"][0]["after"] == 25

    after = client.get("/api/reading/en-a1-my-family", headers=headers).json()
    assert after["progress"]["completed"] is True
    assert after["progress"]["bestScore"] == 25
    assert after["progress"]["attempts"] == 1
    listing_after = client.get("/api/reading", headers=headers).json()
    done = next(item for item in listing_after["texts"] if item["id"] == "en-a1-my-family")
    assert done["completed"] is True

    # Sessão de estudo registrada no histórico
    history = client.get("/api/progress/history?activityType=reading", headers=headers).json()
    assert history["total"] == 1
    assert history["items"][0]["activityType"] == "reading"
    assert history["items"][0]["title"] == TEXTS["en-a1-my-family"]["title"]

    no_answers = client.post(
        "/api/reading/en-a1-my-family/submit", headers=headers, json={"answers": {}}
    )
    assert no_answers.status_code == 400


def test_listening_listing_detail_submit_and_xp(client, headers):
    enroll(client, headers, "en", "A1")
    listing = client.get("/api/listening", headers=headers).json()
    assert listing["language"]["id"] == "en"
    assert len(listing["items"]) == 5
    assert listing["availableLevels"] == ["A1", "A2", "B1", "B2"]
    assert all(item["questionCount"] == 3 for item in listing["items"])

    detail = client.get("/api/listening/en-a1-coffee-shop", headers=headers).json()
    item = detail["item"]
    assert item["title"] == LISTENING["en-a1-coffee-shop"]["title"]
    assert item["transcript"]
    assert item["hasAudio"] == bool(LISTENING["en-a1-coffee-shop"].get("audioUrl"))
    assert len(detail["questions"]) == 3
    for question in detail["questions"]:
        assert set(question.keys()) == {"id", "question", "options"}
    assert detail["xp"] == {"perCorrect": 10, "completionBonus": 20}
    assert client.get("/api/listening/nao-existe", headers=headers).status_code == 404

    source_questions = LISTENING["en-a1-coffee-shop"]["questions"]
    answers = {
        source_questions[0]["id"]: source_questions[0]["correctAnswer"],
        source_questions[1]["id"]: source_questions[1]["correctAnswer"],
    }
    submitted = client.post(
        "/api/listening/en-a1-coffee-shop/submit", headers=headers, json={"answers": answers}
    )
    assert submitted.status_code == 200, submitted.text
    result = submitted.json()
    assert result["total"] == 3
    assert result["correct"] == 2
    assert result["incorrect"] == 1
    assert result["scorePercent"] == 67
    assert result["xp"]["baseXP"] == 2 * 10 + 20
    assert result["xp"]["xpEarned"] == 40
    assert result["masteryChanges"][0]["topic"] == "Compreensão auditiva"
    assert result["masteryChanges"][0]["after"] == 51
    assert result["progress"]["completed"] is True

    after = client.get("/api/listening", headers=headers).json()["items"]
    done = next(x for x in after if x["id"] == "en-a1-coffee-shop")
    assert done["completed"] is True and done["bestScore"] == 67

    history = client.get("/api/progress/history?activityType=listening", headers=headers).json()
    assert history["total"] == 1
    assert history["items"][0]["activityType"] == "listening"

    no_answers = client.post(
        "/api/listening/en-a1-coffee-shop/submit", headers=headers, json={"answers": {}}
    )
    assert no_answers.status_code == 400


def test_writing_prompts_submission_feedback_and_xp(client, headers):
    enroll(client, headers, "en", "A1")
    listing = client.get("/api/writing/prompts", headers=headers).json()
    assert listing["language"]["id"] == "en"
    assert {p["id"] for p in listing["prompts"]} >= {"en-a1-introduce-yourself"}
    assert listing["xpForSubmission"] == 20
    a1 = client.get("/api/writing/prompts?level=A1", headers=headers).json()
    assert {p["id"] for p in a1["prompts"]} == {"en-a1-introduce-yourself", "en-a1-translate-sentences"}

    detail = client.get("/api/writing/prompts/en-a1-introduce-yourself", headers=headers).json()
    prompt = detail["prompt"]
    assert prompt["title"] == PROMPTS["en-a1-introduce-yourself"]["title"]
    assert prompt["instructions"] and prompt["prompt"]
    assert detail["latestSubmission"] is None
    assert detail["submissionsCount"] == 0

    too_short = client.post(
        "/api/writing/submit",
        headers=headers,
        json={"promptId": "en-a1-introduce-yourself", "content": "Hi"},
    )
    assert too_short.status_code == 400

    missing = client.post(
        "/api/writing/submit",
        headers=headers,
        json={"promptId": "nao-existe", "content": "Hello, my name is Ana and I like books."},
    )
    assert missing.status_code == 404

    content = (
        "She go to school every day. I like reading books and playing soccer with my friends. "
        "My name is Ana and I am a student. I want to learn English to travel and meet new people."
    )
    submitted = client.post(
        "/api/writing/submit",
        headers=headers,
        json={"promptId": "en-a1-introduce-yourself", "content": content},
    )
    assert submitted.status_code == 200, submitted.text
    result = submitted.json()
    submission = result["submission"]
    assert submission["promptId"] == "en-a1-introduce-yourself"
    assert submission["content"] == content
    assert submission["wordCount"] >= 10
    evaluation = submission["evaluation"]
    assert evaluation["correctedText"].startswith("She goes")
    assert any(c["original"].lower() == "she go" for c in evaluation["corrections"])
    assert evaluation["wordCount"] == submission["wordCount"]
    assert evaluation["meetsMinWords"] is True
    assert evaluation["meetsMaxWords"] is True
    for key in (
        "grammarScore",
        "vocabularyScore",
        "spellingScore",
        "structureScore",
        "clarityScore",
        "overallScore",
        "summary",
        "suggestions",
    ):
        assert key in evaluation
    assert result["xp"]["baseXP"] == 20
    assert result["xp"]["xpEarned"] == 20
    assert result["xp"]["totalXP"] == 20
    assert result["masteryChanges"][0]["topic"] == "Escrita"
    assert result["masteryChanges"][0]["isCorrect"] is True
    assert result["remainingToday"] == 99

    after = client.get("/api/writing/prompts/en-a1-introduce-yourself", headers=headers).json()
    assert after["submissionsCount"] == 1
    assert after["latestSubmission"]["content"] == content
    assert after["prompt"]["bestScore"] == evaluation["overallScore"]
    assert after["prompt"]["completed"] is True

    listing_after = client.get("/api/writing/prompts", headers=headers).json()
    prompt_after = next(p for p in listing_after["prompts"] if p["id"] == "en-a1-introduce-yourself")
    assert prompt_after["completed"] is True and prompt_after["attempts"] == 1

    submissions = client.get("/api/writing/submissions", headers=headers).json()["submissions"]
    assert len(submissions) == 1
    assert submissions[0]["overallScore"] == evaluation["overallScore"]
    filtered = client.get(
        "/api/writing/submissions?promptId=nao-existe", headers=headers
    ).json()["submissions"]
    assert filtered == []

    history = client.get("/api/progress/history?activityType=writing", headers=headers).json()
    assert history["total"] == 1
    assert history["items"][0]["activityType"] == "writing"
    assert history["items"][0]["scorePercent"] == evaluation["overallScore"]
