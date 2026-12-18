from __future__ import annotations

import random
import re
import unicodedata
from typing import Any

_PUNCT = re.compile(r"[^\w\s]", flags=re.UNICODE)
_SPACES = re.compile(r"\s+", flags=re.UNICODE)


def normalize_text(value: Any) -> str:
    """Normaliza respostas para comparação tolerante (caixa, acentos, pontuação e espaços)."""
    if value is None:
        return ""
    text = str(value).replace("’", "'")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = _PUNCT.sub(" ", text)
    return _SPACES.sub(" ", text).strip()


def _accepted_answers(exercise: dict[str, Any]) -> list[str]:
    accepted: list[str] = []
    correct = exercise.get("correctAnswer")
    if isinstance(correct, list):
        accepted.append(" ".join(str(item) for item in correct))
    elif correct is not None:
        accepted.append(str(correct))
    for extra in exercise.get("acceptAnswers") or []:
        accepted.append(str(extra))
    return [normalize_text(item) for item in accepted if normalize_text(item)]


def check_answer(exercise: dict[str, Any], answer: Any) -> bool:
    exercise_type = exercise.get("type")
    correct = exercise.get("correctAnswer")

    if exercise_type == "order_words":
        if isinstance(answer, list):
            given = normalize_text(" ".join(str(item) for item in answer))
        else:
            given = normalize_text(answer)
        expected = normalize_text(
            " ".join(str(item) for item in correct) if isinstance(correct, list) else correct
        )
        return bool(given) and given == expected

    if exercise_type == "matching":
        if not isinstance(answer, dict) or not isinstance(correct, dict):
            return False
        if set(answer.keys()) != set(correct.keys()):
            return False
        return all(normalize_text(answer[key]) == normalize_text(value) for key, value in correct.items())

    if isinstance(answer, bool):
        return False

    # Múltipla escolha pode enviar o texto da alternativa ou o índice
    if exercise_type in {"multiple_choice", "identify_error"} and isinstance(answer, int):
        options = exercise.get("options") or []
        if 0 <= answer < len(options):
            answer = options[answer]

    if isinstance(answer, list):
        answer = " ".join(str(item) for item in answer)

    given = normalize_text(answer)
    if not given:
        return False
    return given in _accepted_answers(exercise)


def public_exercise(exercise: dict[str, Any]) -> dict[str, Any]:
    """Remove gabarito e explicação antes de enviar o exercício ao cliente."""
    public: dict[str, Any] = {
        "id": exercise["id"],
        "lessonId": exercise.get("lessonId"),
        "languageId": exercise.get("languageId"),
        "level": exercise.get("level"),
        "type": exercise["type"],
        "question": exercise["question"],
        "difficulty": exercise.get("difficulty", "medium"),
        "topic": exercise.get("topic"),
        "points": exercise.get("points", 10),
    }
    if exercise.get("options"):
        public["options"] = exercise["options"]
    if exercise["type"] == "matching":
        pairs = exercise.get("pairs") or []
        rights = [pair["right"] for pair in pairs]
        rng = random.Random(str(exercise.get("id", "pairs")))
        rng.shuffle(rights)
        public["pairs"] = [{"left": pair["left"]} for pair in pairs]
        public["options"] = rights
    if exercise.get("context"):
        public["context"] = exercise["context"]
    if exercise.get("wordBank"):
        public["wordBank"] = exercise["wordBank"]
    return public
