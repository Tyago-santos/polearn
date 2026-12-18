from __future__ import annotations

import asyncio

from app.modules.teacher.service import build_student_context
from tests.conftest import answers_for_lesson, auth_headers, enroll


def test_teacher_modes_and_conversation_flow(client, headers):
    modes = client.get("/api/teacher/modes", headers=headers).json()["modes"]
    assert [m["id"] for m in modes] == [
        "duvidas",
        "professor",
        "corretor",
        "conversacao",
        "exercicios",
        "preparacao",
    ]
    assert all(m["title"] and m["description"] and m["placeholder"] for m in modes)

    # Sem idioma selecionado não é possível iniciar
    no_lang = auth_headers("teacher-sem-idioma")
    blocked = client.post(
        "/api/teacher/conversations", headers=no_lang, json={"mode": "duvidas"}
    )
    assert blocked.status_code == 400
    assert blocked.json()["error"]["code"] == "language_not_selected"

    enroll(client, headers, "en", "A1")
    created = client.post(
        "/api/teacher/conversations",
        headers=headers,
        json={"mode": "duvidas", "title": "Do x Does"},
    )
    assert created.status_code == 200
    conv = created.json()["conversation"]
    conversation_id = conv["id"]
    assert conv["mode"] == "duvidas"
    assert conv["modeTitle"] == "Tirar dúvidas"
    assert conv["title"] == "Do x Does"
    assert conv["messages"] == []

    reply = client.post(
        f"/api/teacher/conversations/{conversation_id}/messages",
        headers=headers,
        json={"content": "Qual a diferença entre do e does?"},
    )
    assert reply.status_code == 200, reply.text
    data = reply.json()
    assert "do" in data["reply"]["content"].lower()
    assert "does" in data["reply"]["content"].lower()
    assert data["userMessage"]["role"] == "user"
    assert data["reply"]["role"] == "assistant"
    assert data["conversation"]["messageCount"] == 2
    # Mensagem com IA não dá XP base, mas conta para conquista de primeiro chat (+20)
    assert data["xp"]["baseXP"] == 0
    assert data["xp"]["xpEarned"] == 20
    assert any(a["id"] == "first-ai-chat" for a in data["xp"]["newAchievements"])
    assert data["remainingToday"] == 99
    assert "GEMINI_API_KEY" not in str(data)

    # Listagem e detalhe
    listing = client.get("/api/teacher/conversations", headers=headers).json()
    assert len(listing["conversations"]) == 1
    assert listing["conversations"][0]["messageCount"] == 2
    assert "messages" not in listing["conversations"][0]
    assert listing["conversations"][0]["lastMessagePreview"]

    detail = client.get(f"/api/teacher/conversations/{conversation_id}", headers=headers).json()
    assert len(detail["conversation"]["messages"]) == 2

    # Isolamento entre usuários
    other = auth_headers("teacher-outro")
    enroll(client, other, "en", "A1")
    assert client.get(f"/api/teacher/conversations/{conversation_id}", headers=other).status_code == 404
    assert (
        client.post(
            f"/api/teacher/conversations/{conversation_id}/messages",
            headers=other,
            json={"content": "oi"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/teacher/conversations/{conversation_id}", headers=other).status_code == 404

    deleted = client.delete(f"/api/teacher/conversations/{conversation_id}", headers=headers)
    assert deleted.status_code == 200
    assert client.get(f"/api/teacher/conversations/{conversation_id}", headers=headers).status_code == 404


def test_teacher_corrector_uses_real_student_performance(client, headers):
    enroll(client, headers, "en", "A2")
    # Erra todos os exercícios de Simple Past -> tópico fraco com erros recorrentes
    start = client.post("/api/lessons/en-a2-simple-past/start", headers=headers).json()
    client.post(
        f"/api/sessions/{start['sessionId']}/submit",
        headers=headers,
        json={"answers": answers_for_lesson("en-a2-simple-past", correct=False)},
    )

    created = client.post(
        "/api/teacher/conversations", headers=headers, json={"mode": "corretor"}
    ).json()["conversation"]
    reply = client.post(
        f"/api/teacher/conversations/{created['id']}/messages",
        headers=headers,
        json={"content": "She go to school every day."},
    ).json()
    content = reply["reply"]["content"]
    assert "She goes" in content
    assert "Simple Past" in content
    assert "goes" in content.lower()

    # build_student_context reflete dados reais do aluno
    ctx = client.app.state.ctx
    user_doc = asyncio.run(ctx.store.get("users", "user-1"))
    context = asyncio.run(build_student_context(ctx, user_doc, "en"))
    assert context["language"] == "Inglês"
    assert context["level"] == "A2"
    assert context["weakTopics"] == ["Simple Past"]
    assert context["weakTopicsDetail"][0]["masteryPercent"] == 12
    assert context["recurringErrors"][0]["topic"] == "Simple Past"
    assert len(context["recentMistakes"]) == 5
    assert context["recentMistakes"][0]["correctAnswer"] is not None
    assert context["recentActivities"][0]["type"] == "lesson"
    assert context["vocabularyCount"] == 0


def test_teacher_saves_vocabulary_in_context(client, headers):
    enroll(client, headers, "en", "A1")
    client.post("/api/vocabulary/items", headers=headers, json={"vocabularyId": "en-hello"})
    ctx = client.app.state.ctx
    user_doc = asyncio.run(ctx.store.get("users", "user-1"))
    context = asyncio.run(build_student_context(ctx, user_doc, "en"))
    assert context["vocabularyLearned"] == ["hello"]
    assert context["vocabularyCount"] == 1


def test_conversation_scenarios_and_session_flow(client, headers):
    enroll(client, headers, "en", "A1")
    listing = client.get("/api/conversation/scenarios", headers=headers).json()
    assert listing["language"]["id"] == "en"
    assert len(listing["scenarios"]) == 6
    assert all(item["completed"] is False for item in listing["scenarios"])
    restaurant = next(s for s in listing["scenarios"] if s["id"] == "en-a1-restaurant")
    assert restaurant["openingLine"]
    assert restaurant["goals"] and restaurant["keyPhrases"]
    assert restaurant["aiRole"]

    # Filtro por nível: A2 tem 2 cenários
    a2 = client.get("/api/conversation/scenarios?level=A2", headers=headers).json()
    assert {s["id"] for s in a2["scenarios"]} == {"en-a2-job-interview", "en-a2-daily-routine"}

    created = client.post(
        "/api/conversation/sessions", headers=headers, json={"scenarioId": "en-a1-restaurant"}
    )
    assert created.status_code == 200
    session = created.json()["session"]
    session_id = session["id"]
    assert session["status"] == "in_progress"
    assert len(session["messages"]) == 1
    assert session["messages"][0]["role"] == "assistant"

    # Finalizar sem mensagem do aluno -> erro
    no_msg = client.post(f"/api/conversation/sessions/{session_id}/evaluate", headers=headers)
    assert no_msg.status_code == 400

    sent = client.post(
        f"/api/conversation/sessions/{session_id}/messages",
        headers=headers,
        json={"content": "A table for two, please."},
    )
    assert sent.status_code == 200
    sent_data = sent.json()
    assert sent_data["userMessage"]["content"] == "A table for two, please."
    assert sent_data["reply"]["role"] == "assistant"
    assert "course" in sent_data["reply"]["content"].lower()
    assert len(sent_data["session"]["messages"]) == 3

    evaluated = client.post(f"/api/conversation/sessions/{session_id}/evaluate", headers=headers)
    assert evaluated.status_code == 200, evaluated.text
    result = evaluated.json()
    assert result["alreadyCompleted"] is False
    evaluation = result["evaluation"]
    assert evaluation["communicationScore"] >= 60
    assert evaluation["grammarScore"] > 0
    assert evaluation["overallScore"] > 0
    assert isinstance(evaluation["communicationIssues"], list)
    assert isinstance(evaluation["grammarErrors"], list)
    assert len(evaluation["perMessageFeedback"]) == 1
    assert evaluation["perMessageFeedback"][0]["content"] == "A table for two, please."
    assert result["session"]["status"] == "completed"
    # 40 base + 30 conquista primeira conversa + 50 meta diária (atingida com a conquista)
    # + 100 desafio semanal de conversação
    assert result["xp"]["baseXP"] == 40
    assert result["xp"]["xpEarned"] == 220
    assert result["xp"]["totalXP"] == 220
    assert result["xp"]["challengesCompleted"] == ["weekly-conversation"]
    assert any(a["id"] == "first-conversation" for a in result["xp"]["newAchievements"])
    assert result["masteryChanges"][0]["topic"] == "Conversação"
    assert result["masteryChanges"][0]["after"] == 60

    # Avaliação idempotente não duplica XP
    again = client.post(f"/api/conversation/sessions/{session_id}/evaluate", headers=headers).json()
    assert again["alreadyCompleted"] is True
    assert again["xp"] is None
    assert client.get("/api/me", headers=headers).json()["totalXP"] == 220

    # Sessão finalizada não aceita novas mensagens
    late = client.post(
        f"/api/conversation/sessions/{session_id}/messages",
        headers=headers,
        json={"content": "Thanks!"},
    )
    assert late.status_code == 400

    scenario_after = client.get("/api/conversation/scenarios", headers=headers).json()["scenarios"]
    assert next(s for s in scenario_after if s["id"] == "en-a1-restaurant")["completed"] is True

    history = client.get("/api/conversation/sessions", headers=headers).json()["sessions"]
    assert len(history) == 1
    assert history[0]["status"] == "completed"
    assert history[0]["messageCount"] == 3
    assert history[0]["overallScore"] == evaluation["overallScore"]

    other = auth_headers("conversa-outro")
    enroll(client, other, "en", "A1")
    assert client.get(f"/api/conversation/sessions/{session_id}", headers=other).status_code == 404
    assert (
        client.post(
            f"/api/conversation/sessions/{session_id}/messages",
            headers=other,
            json={"content": "hi"},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/conversation/sessions/{session_id}", headers=other).status_code == 404
    assert client.delete(f"/api/conversation/sessions/{session_id}", headers=headers).status_code == 200


def test_conversation_separates_grammar_from_communication(client, headers):
    enroll(client, headers, "en", "A1")
    created = client.post(
        "/api/conversation/sessions", headers=headers, json={"scenarioId": "en-a1-meeting-someone"}
    ).json()["session"]
    session_id = created["id"]
    client.post(
        f"/api/conversation/sessions/{session_id}/messages",
        headers=headers,
        json={"content": "Hello! She go to school every day and I like music."},
    )
    result = client.post(f"/api/conversation/sessions/{session_id}/evaluate", headers=headers).json()
    evaluation = result["evaluation"]
    assert evaluation["grammarScore"] < 88  # penalizada pelo erro
    assert evaluation["communicationScore"] >= 70  # comunicação preservada
    assert evaluation["grammarErrors"]
    assert evaluation["grammarErrors"][0]["original"].lower() == "she go"
    assert "goes" in evaluation["grammarErrors"][0]["correction"]
    assert result["masteryChanges"][0]["isCorrect"] is True
    assert "Conversação" in [c["topic"] for c in result["masteryChanges"]]

    # Idioma espanhol usa cenários próprios e contexto do idioma
    enroll(client, headers, "es", "A1")
    es_scenarios = client.get("/api/conversation/scenarios", headers=headers).json()["scenarios"]
    assert [s["id"] for s in es_scenarios] == ["es-a1-cafe"]
