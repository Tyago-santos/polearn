from __future__ import annotations

from tests.conftest import auth_headers, enroll


def test_vocabulary_catalog_and_saving(client, headers):
    enroll(client, headers, "en", "A1")
    response = client.get("/api/vocabulary", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["language"]["id"] == "en"
    assert len(data["catalog"]) >= 30
    assert data["myVocabulary"] == []
    assert "Saudações" in data["categories"]
    assert data["stats"] == {"total": 0, "favorites": 0, "learned": 0, "due": 0}

    filtered = client.get("/api/vocabulary?level=A1&category=Saudações", headers=headers).json()
    assert filtered["catalog"]
    assert all(item["level"] == "A1" and item["category"] == "Saudações" for item in filtered["catalog"])
    search = client.get("/api/vocabulary?search=family", headers=headers).json()
    assert any(item["id"] == "en-family" for item in search["catalog"])
    assert all("family" in f"{i['word']} {i['translation']} {i['definition']}".lower() for i in search["catalog"])

    saved = client.post("/api/vocabulary/items", headers=headers, json={"vocabularyId": "en-hello"})
    assert saved.status_code == 200
    assert saved.json()["alreadySaved"] is False
    assert saved.json()["item"]["word"] == "hello"
    assert saved.json()["item"]["nextReviewAt"] is not None

    again = client.post("/api/vocabulary/items", headers=headers, json={"vocabularyId": "en-hello"})
    assert again.status_code == 200
    assert again.json()["alreadySaved"] is True

    missing = client.post("/api/vocabulary/items", headers=headers, json={"vocabularyId": "nao-existe"})
    assert missing.status_code == 404

    custom = client.post(
        "/api/vocabulary/items",
        headers=headers,
        json={
            "word": "serendipity",
            "translation": "serendipidade",
            "pronunciation": "/ˌserənˈdipəti/",
            "definition": "finding something good by chance",
            "examples": ["It was pure serendipity."],
            "category": "Personalizado",
            "level": "B2",
        },
    )
    assert custom.status_code == 200
    item = custom.json()["item"]
    assert item["custom"] is True
    assert item["level"] == "B2"
    assert item["vocabularyId"].startswith("custom-")

    duplicate_custom = client.post(
        "/api/vocabulary/items",
        headers=headers,
        json={"word": "Serendipity", "translation": "outra"},
    )
    assert duplicate_custom.json()["alreadySaved"] is True

    invalid = client.post("/api/vocabulary/items", headers=headers, json={"word": "sozinha"})
    assert invalid.status_code == 400

    listing = client.get("/api/vocabulary", headers=headers).json()
    assert listing["stats"]["total"] == 2
    assert len(listing["myVocabulary"]) == 2
    catalog_hello = next(item for item in listing["catalog"] if item["id"] == "en-hello")
    assert catalog_hello["saved"] is True

    # Favoritar
    fav = client.patch(
        "/api/vocabulary/items/en-hello", headers=headers, json={"favorite": True}
    )
    assert fav.status_code == 200
    assert fav.json()["item"]["favorite"] is True
    favorites = client.get("/api/vocabulary?favorites=true", headers=headers).json()
    assert [item["vocabularyId"] for item in favorites["myVocabulary"]] == ["en-hello"]
    assert favorites["stats"]["favorites"] == 1

    # Remover
    removed = client.delete("/api/vocabulary/items/en-hello", headers=headers)
    assert removed.status_code == 200
    assert client.delete("/api/vocabulary/items/en-hello", headers=headers).status_code == 404


def test_sm2_review_flow_and_xp(client, headers):
    enroll(client, headers, "en", "A1")
    client.post("/api/vocabulary/items", headers=headers, json={"vocabularyId": "en-hello"})
    client.post("/api/vocabulary/items", headers=headers, json={"vocabularyId": "en-water"})

    review = client.get("/api/vocabulary/review", headers=headers)
    assert review.status_code == 200
    data = review.json()
    assert data["totalDue"] == 2
    assert data["totalSaved"] == 2
    assert len(data["cards"]) == 2
    assert data["xpForCompletion"] == 15

    # easy (q=5): repetitions 1, intervalo 1 dia, domínio 35%
    good = client.post(
        "/api/vocabulary/items/en-hello/review", headers=headers, json={"grade": "easy"}
    )
    assert good.status_code == 200
    result = good.json()
    assert result["masteryBefore"] == 0
    assert result["masteryAfter"] == 35
    item = result["item"]
    assert item["repetitions"] == 1
    assert item["intervalDays"] == 1
    assert item["easeFactor"] > 2.5
    assert item["reviewCount"] == 1
    assert item["learned"] is False
    assert item["nextReviewAt"] > item["lastReviewedAt"]

    # again (q=2): repetitions 0, intervalo curto (~10 min), domínio reduz
    again = client.post(
        "/api/vocabulary/items/en-water/review", headers=headers, json={"grade": "again"}
    ).json()
    assert again["item"]["repetitions"] == 0
    assert again["item"]["intervalDays"] == 0.007
    assert again["item"]["easeFactor"] == 2.18
    assert again["masteryAfter"] == 0

    # Cartões revisados saíram da fila de due
    after = client.get("/api/vocabulary/review", headers=headers).json()
    assert after["totalDue"] == 0
    assert after["cards"] == []
    assert after["nextReviewAt"] is not None

    me = client.get("/api/me", headers=headers).json()
    assert me["stats"]["flashcardsReviewed"] == 2
    assert me["totalXP"] == 0  # revisar cartão isolado não dá XP; concluir a revisão dá

    complete = client.post(
        "/api/vocabulary/review/complete",
        headers=headers,
        json={"languageId": "en", "reviewedCount": 2},
    )
    assert complete.status_code == 200
    completed = complete.json()
    assert completed["xpAwardedForReview"] is True
    assert completed["reviewedCount"] == 2
    assert completed["xp"]["baseXP"] == 15
    assert completed["xp"]["xpEarned"] == 15

    # Concluir novamente no mesmo dia não paga os 15 XP duas vezes
    second_complete = client.post(
        "/api/vocabulary/review/complete",
        headers=headers,
        json={"languageId": "en", "reviewedCount": 1},
    ).json()
    assert second_complete["xpAwardedForReview"] is False
    assert second_complete["xp"]["xpEarned"] == 0

    me = client.get("/api/me", headers=headers).json()
    assert me["totalXP"] == 15
    assert me["today"]["xp"] == 15

    empty_complete = client.post(
        "/api/vocabulary/review/complete", headers=headers, json={"reviewedCount": 0}
    )
    assert empty_complete.status_code == 400
    invalid_grade = client.post(
        "/api/vocabulary/items/en-hello/review", headers=headers, json={"grade": "perfeito"}
    )
    assert invalid_grade.status_code == 422


def test_vocabulary_isolated_per_user_and_language(client, headers):
    enroll(client, headers, "en", "A1")
    client.post("/api/vocabulary/items", headers=headers, json={"vocabularyId": "en-hello"})

    other = auth_headers("user-2")
    enroll(client, other, "en", "A1")
    other_vocab = client.get("/api/vocabulary", headers=other).json()
    assert other_vocab["myVocabulary"] == []
    assert other_vocab["stats"]["total"] == 0
    # Não pode editar/remover item de outro usuário
    assert client.patch("/api/vocabulary/items/en-hello", headers=other, json={"favorite": True}).status_code == 404
    assert client.delete("/api/vocabulary/items/en-hello", headers=other).status_code == 404
    assert client.post("/api/vocabulary/items/en-hello/review", headers=other, json={"grade": "good"}).status_code == 404

    # Idioma diferente tem catálogo próprio
    enroll(client, headers, "es", "A1")
    es_vocab = client.get("/api/vocabulary?languageId=es", headers=headers).json()
    assert es_vocab["language"]["id"] == "es"
    assert es_vocab["myVocabulary"] == []
    assert all(item["languageId"] == "es" for item in es_vocab["catalog"])
