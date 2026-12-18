from __future__ import annotations

# Teste de nivelamento com respostas mantidas exclusivamente no servidor.
PLACEMENT_TESTS: dict[str, dict] = {
    "en": {
        "languageId": "en",
        "title": "Teste de nivelamento de inglês",
        "description": "Responda 14 perguntas de dificuldade crescente para estimarmos seu nível CEFR.",
        "questions": [
            {"id": "p1", "level": "A1", "topic": "Apresentações pessoais", "question": "Hello, ___ name is Maria.", "options": ["My", "I", "Me", "You"], "correctAnswer": "My", "explanation": "Usamos o possessivo 'My' antes de 'name'."},
            {"id": "p2", "level": "A1", "topic": "Verb to be", "question": "She ___ a teacher.", "options": ["am", "is", "are", "be"], "correctAnswer": "is", "explanation": "Com 'she' usamos 'is'."},
            {"id": "p3", "level": "A1", "topic": "Simple Present", "question": "They ___ soccer every Sunday.", "options": ["plays", "play", "playing", "played"], "correctAnswer": "play", "explanation": "Com 'they' o verbo fica na forma base: play."},
            {"id": "p4", "level": "A1", "topic": "Simple Present", "question": "___ you like coffee?", "options": ["Do", "Does", "Is", "Are"], "correctAnswer": "Do", "explanation": "Com 'you' usamos o auxiliar 'Do'."},
            {"id": "p5", "level": "A2", "topic": "Simple Past", "question": "I ___ to the beach last weekend.", "options": ["go", "goes", "went", "gone"], "correctAnswer": "went", "explanation": "'Last weekend' pede o Simple Past: go → went."},
            {"id": "p6", "level": "A2", "topic": "Comparativos e superlativos", "question": "She is ___ than her sister.", "options": ["tall", "taller", "tallest", "more tall"], "correctAnswer": "taller", "explanation": "Comparativo de 'tall': taller than."},
            {"id": "p7", "level": "A2", "topic": "Present Continuous", "question": "Look! They ___ playing tennis.", "options": ["is", "am", "are", "be"], "correctAnswer": "are", "explanation": "Com 'they' usamos 'are' no Present Continuous."},
            {"id": "p8", "level": "B1", "topic": "Present Perfect", "question": "I ___ never been to Canada.", "options": ["has", "have", "had", "am"], "correctAnswer": "have", "explanation": "Com 'I' usamos 'have' + particípio no Present Perfect."},
            {"id": "p9", "level": "B1", "topic": "First Conditional", "question": "If it rains, we ___ at home.", "options": ["stay", "stayed", "will stay", "would stay"], "correctAnswer": "will stay", "explanation": "First Conditional: if + presente, will + verbo base."},
            {"id": "p10", "level": "B1", "topic": "Passive Voice", "question": "This book ___ written by a famous author.", "options": ["is", "was", "were", "did"], "correctAnswer": "was", "explanation": "Passiva no Simple Past singular: was + particípio."},
            {"id": "p11", "level": "B2", "topic": "Second Conditional", "question": "If I ___ more time, I would learn French.", "options": ["have", "had", "will have", "would have"], "correctAnswer": "had", "explanation": "Second Conditional: if + Simple Past, would + verbo base."},
            {"id": "p12", "level": "B2", "topic": "Reported Speech", "question": "She said she ___ tired.", "options": ["is", "was", "were", "be"], "correctAnswer": "was", "explanation": "No discurso indireto, o presente 'is' geralmente recua para 'was'."},
            {"id": "p13", "level": "C1", "topic": "Past Perfect", "question": "By the time we arrived, the movie ___.", "options": ["already started", "has already started", "had already started", "was already start"], "correctAnswer": "had already started", "explanation": "Ação anterior a outra no passado usa Past Perfect: had + particípio."},
            {"id": "p14", "level": "C1", "topic": "Subjunctive", "question": "I'd rather you ___ tell anyone about this.", "options": ["don't", "didn't", "won't", "haven't"], "correctAnswer": "didn't", "explanation": "Após 'I'd rather you', usa-se o passado com sentido de presente/futuro: didn't."},
        ],
    }
}


def score_placement(answers: dict[str, str]) -> dict:
    test = PLACEMENT_TESTS["en"]
    questions = test["questions"]
    correct = 0
    by_level: dict[str, dict[str, int]] = {}
    corrections = []
    for question in questions:
        given = answers.get(question["id"])
        is_correct = isinstance(given, str) and given.strip() == question["correctAnswer"]
        if is_correct:
            correct += 1
        level_stats = by_level.setdefault(question["level"], {"correct": 0, "total": 0})
        level_stats["total"] += 1
        if is_correct:
            level_stats["correct"] += 1
        corrections.append(
            {
                "questionId": question["id"],
                "isCorrect": is_correct,
                "correctAnswer": question["correctAnswer"],
                "explanation": question["explanation"],
            }
        )
    total = len(questions)
    if correct <= 3:
        recommended = "A1"
    elif correct <= 6:
        recommended = "A2"
    elif correct <= 9:
        recommended = "B1"
    elif correct <= 11:
        recommended = "B2"
    elif correct <= 13:
        recommended = "C1"
    else:
        recommended = "C2"
    return {
        "score": correct,
        "total": total,
        "percentage": round(correct / total * 100),
        "recommendedLevel": recommended,
        "byLevel": by_level,
        "corrections": corrections,
    }
