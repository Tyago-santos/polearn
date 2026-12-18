from __future__ import annotations

import base64
import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.content.exercises import EXERCISES
from app.main import create_app

EXERCISE_BY_ID = {item["id"]: item for item in EXERCISES}


def make_token(uid: str = "user-1", email: str | None = None, name: str = "Usuário Teste") -> str:
    payload = {
        "uid": uid,
        "email": email or f"{uid}@test.dev",
        "name": name,
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode("ascii").rstrip("=")
    return f"dev.{raw}"


def auth_headers(uid: str = "user-1", name: str = "Usuário Teste") -> dict[str, str]:
    return {"Authorization": f"Bearer {make_token(uid=uid, name=name)}"}


def enroll(client: TestClient, headers: dict[str, str], language_id: str = "en", level: str = "A1") -> dict[str, Any]:
    response = client.post(
        "/api/me/languages",
        headers=headers,
        json={"languageId": language_id, "level": level},
    )
    assert response.status_code == 200, response.text
    return response.json()


def answers_for_lesson(lesson_id: str, *, correct: bool = True) -> list[dict[str, Any]]:
    items = [item for item in EXERCISES if item["lessonId"] == lesson_id]
    result = []
    for item in items:
        if correct:
            answer: Any = item["correctAnswer"]
        else:
            if item["type"] in {"multiple_choice", "identify_error", "drag_drop"}:
                answer = next(option for option in item["options"] if option != item["correctAnswer"])
            elif item["type"] == "order_words":
                answer = list(reversed(item["options"]))
            elif item["type"] == "matching":
                answer = {pair["left"]: "resposta errada" for pair in item["pairs"]}
            else:
                answer = "resposta incorreta"
        result.append({"exerciseId": item["id"], "answer": answer})
    return result


def answers_for_exercises(exercises: list[dict[str, Any]], *, correct: bool = True) -> list[dict[str, Any]]:
    """Monta respostas para exercícios públicos (de lição ou prática) usando o banco de conteúdo."""
    by_question = {
        (item["question"], tuple(item.get("options") or [])): item for item in EXERCISES
    }
    result: list[dict[str, Any]] = []
    for exercise in exercises:
        source = by_question.get((exercise["question"], tuple(exercise.get("options") or [])))
        if source is None:
            answer = exercise.get("options", [None])[0] if exercise.get("options") else "resposta"
            result.append({"exerciseId": exercise["id"], "answer": answer})
            continue
        if correct:
            answer = source["correctAnswer"]
        elif source["type"] in {"multiple_choice", "identify_error", "drag_drop"}:
            answer = next(option for option in source["options"] if option != source["correctAnswer"])
        else:
            answer = "resposta incorreta"
        result.append({"exerciseId": exercise["id"], "answer": answer})
    return result


@pytest.fixture()
def settings() -> Settings:
    return Settings(
        _env_file=None,
        app_env="test",
        data_backend="memory",
        auth_mode="dev",
        ai_provider="stub",
        seed_on_start=True,
        ai_daily_limit=100,
        log_level="WARNING",
    )


@pytest.fixture()
def app(settings: Settings):
    return create_app(settings)


@pytest.fixture()
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def headers() -> dict[str, str]:
    return auth_headers("user-1")
