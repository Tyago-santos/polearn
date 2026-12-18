from __future__ import annotations

import json
import re
from typing import Any

from app.core.errors import AiServiceError

_RULES: list[tuple[re.Pattern[str], str, str, str]] = [
    (
        re.compile(r"\b(she|he|it)\s+go\b", re.IGNORECASE),
        r"\1 goes",
        "Na terceira pessoa do singular (he/she/it) no Simple Present, o verbo recebe -es: go → goes.",
        "grammar",
    ),
    (
        re.compile(r"\b(she|he|it)\s+don't\b", re.IGNORECASE),
        r"\1 doesn't",
        "Com he/she/it usamos doesn't (does not) na negativa do Simple Present.",
        "grammar",
    ),
    (
        re.compile(r"\b(she|he|it)\s+like\b", re.IGNORECASE),
        r"\1 likes",
        "Na terceira pessoa do singular, o verbo like vira likes.",
        "grammar",
    ),
    (
        re.compile(r"\b(she|he|it)\s+have\b", re.IGNORECASE),
        r"\1 has",
        "Na terceira pessoa do singular, have vira has.",
        "grammar",
    ),
    (
        re.compile(r"\b(she|he|it)\s+want\b", re.IGNORECASE),
        r"\1 wants",
        "Na terceira pessoa do singular, want vira wants.",
        "grammar",
    ),
    (
        re.compile(r"\bi\s+is\b", re.IGNORECASE),
        "I am",
        "Com o pronome I usamos o verbo to be na forma am.",
        "grammar",
    ),
    (
        re.compile(r"\b(they|we|you)\s+is\b", re.IGNORECASE),
        r"\1 are",
        "Com they/we/you usamos o verbo to be na forma are.",
        "grammar",
    ),
    (
        re.compile(r"\bI\s+am\s+agree\b", re.IGNORECASE),
        "I agree",
        "A expressão correta é 'I agree' (sem o verbo to be).",
        "grammar",
    ),
    (
        re.compile(r"\bi\b"),
        "I",
        "O pronome 'I' é sempre escrito com letra maiúscula em inglês.",
        "spelling",
    ),
]

_TOPIC_TEMPLATES: dict[str, list[dict[str, Any]]] = {
    "simple_past": [
        {
            "type": "multiple_choice",
            "question": "She ___ to school yesterday.",
            "options": ["go", "goes", "went", "going"],
            "correctAnswer": "went",
            "explanation": "Com 'yesterday' (passado) usamos o Simple Past: go → went.",
            "topic": "simple-past",
            "difficulty": "easy",
        },
        {
            "type": "fill_blank",
            "question": "Complete no Simple Past: They ___ (play) soccer last Sunday.",
            "correctAnswer": "played",
            "explanation": "Verbos regulares recebem -ed no Simple Past: play → played.",
            "topic": "simple-past",
            "difficulty": "easy",
        },
        {
            "type": "multiple_choice",
            "question": "Qual frase está correta no Simple Past?",
            "options": [
                "I didn't went to the party.",
                "I didn't go to the party.",
                "I don't went to the party.",
                "I not go to the party.",
            ],
            "correctAnswer": "I didn't go to the party.",
            "explanation": "Depois de didn't usamos o verbo na forma base: didn't go.",
            "topic": "simple-past",
            "difficulty": "medium",
        },
    ],
    "simple_present": [
        {
            "type": "multiple_choice",
            "question": "He ___ coffee every morning.",
            "options": ["drink", "drinks", "drinking", "drank"],
            "correctAnswer": "drinks",
            "explanation": "Com he/she/it no Simple Present o verbo recebe -s: drinks.",
            "topic": "simple-present",
            "difficulty": "easy",
        },
        {
            "type": "multiple_choice",
            "question": "Escolha a pergunta correta.",
            "options": [
                "Does she likes pizza?",
                "Do she like pizza?",
                "Does she like pizza?",
                "Is she like pizza?",
            ],
            "correctAnswer": "Does she like pizza?",
            "explanation": "Com does, o verbo principal volta à forma base: Does she like...?",
            "topic": "simple-present",
            "difficulty": "medium",
        },
    ],
    "verb_to_be": [
        {
            "type": "multiple_choice",
            "question": "I ___ a student.",
            "options": ["am", "is", "are", "be"],
            "correctAnswer": "am",
            "explanation": "Com I usamos am: I am a student.",
            "topic": "verb-to-be",
            "difficulty": "easy",
        },
        {
            "type": "multiple_choice",
            "question": "They ___ my friends.",
            "options": ["am", "is", "are", "be"],
            "correctAnswer": "are",
            "explanation": "Com they usamos are: They are my friends.",
            "topic": "verb-to-be",
            "difficulty": "easy",
        },
    ],
}

_GENERIC_BANK: list[dict[str, Any]] = [
    {
        "type": "multiple_choice",
        "question": "Which word means 'olá' in English?",
        "options": ["Bye", "Hello", "Thanks", "Please"],
        "correctAnswer": "Hello",
        "explanation": "'Hello' é a saudação usada para dizer 'olá'.",
        "topic": "greetings",
    },
    {
        "type": "multiple_choice",
        "question": "What is the plural of 'book'?",
        "options": ["Bookes", "Books", "Bookies", "Book"],
        "correctAnswer": "Books",
        "explanation": "O plural regular de book é books.",
        "topic": "vocabulary",
    },
    {
        "type": "translate",
        "question": "Traduza para o inglês: 'Eu gosto de ler livros.'",
        "correctAnswer": "I like reading books.",
        "acceptAnswers": ["I like to read books.", "I like reading books"],
        "explanation": "like + verbo com -ing (reading) é uma construção comum para gostos.",
        "topic": "vocabulary",
    },
    {
        "type": "identify_error",
        "question": "Qual palavra está incorreta na frase 'She go to school every day.'?",
        "options": ["She", "go", "to", "school"],
        "correctAnswer": "go",
        "explanation": "Com 'she' o verbo correto é 'goes': She goes to school every day.",
        "topic": "simple-present",
    },
    {
        "type": "order_words",
        "question": "Coloque as palavras na ordem correta.",
        "options": ["to", "I", "school", "go"],
        "correctAnswer": ["I", "go", "to", "school"],
        "explanation": "A ordem básica da frase afirmativa em inglês é sujeito + verbo + complemento.",
        "topic": "sentence-structure",
    },
    {
        "type": "matching",
        "question": "Relacione as palavras com as traduções.",
        "pairs": [
            {"left": "water", "right": "água"},
            {"left": "dog", "right": "cachorro"},
            {"left": "book", "right": "livro"},
            {"left": "house", "right": "casa"},
        ],
        "correctAnswer": {"water": "água", "dog": "cachorro", "book": "livro", "house": "casa"},
        "explanation": "Essas são palavras básicas de vocabulário cotidiano.",
        "topic": "vocabulary",
    },
    {
        "type": "drag_drop",
        "question": "Complete a frase: She ___ my sister.",
        "options": ["am", "is", "are", "be"],
        "correctAnswer": "is",
        "explanation": "Com she usamos is: She is my sister.",
        "topic": "verb-to-be",
    },
    {
        "type": "translate",
        "question": "Traduza para o inglês: 'Eles moram no Brasil.'",
        "correctAnswer": "They live in Brazil.",
        "acceptAnswers": ["They live in Brazil"],
        "explanation": "Com 'they' o verbo fica na forma base: live.",
        "topic": "simple-present",
    },
]


def _apply_rules(text: str) -> list[dict[str, str]]:
    corrections: list[dict[str, str]] = []
    updated = text
    for pattern, replacement, explanation, category in _RULES:
        matches = list(pattern.finditer(updated))
        if not matches:
            continue
        for match in matches:
            suggestion = match.expand(replacement) if "\\" in replacement else replacement
            corrections.append(
                {
                    "original": match.group(0),
                    "suggestion": suggestion,
                    "explanation": explanation,
                    "category": category,
                }
            )
        updated = pattern.sub(replacement, updated)
    return corrections, updated  # type: ignore[return-value]


def _clamp(value: int) -> int:
    return max(0, min(100, int(value)))


class StubProvider:
    """Provedor determinístico para desenvolvimento local e testes (sem chamadas externas)."""

    name = "stub"

    async def generate(
        self,
        *,
        task: str,
        system: str,
        prompt: str,
        payload: dict[str, Any],
        json_response: bool,
    ) -> str:
        handler = getattr(self, f"_task_{task}", None)
        if handler is None:
            raise AiServiceError(f"Tarefa de IA não suportada no modo stub: {task}")
        result = handler(payload)
        if json_response:
            return json.dumps(result, ensure_ascii=False)
        return str(result)

    # ------------------------------------------------------------------ teacher
    def _task_teacher_reply(self, payload: dict[str, Any]) -> str:
        content = str(payload.get("content", "")).strip()
        mode = payload.get("mode", "duvidas")
        level = payload.get("level", "A1")
        weak_topics = payload.get("weakTopics") or []
        weak_note = ""
        if weak_topics:
            weak_note = f"\n\n💡 Como você tem dificuldade em **{weak_topics[0]}**, aproveite para revisar esse ponto."

        if mode == "corretor":
            corrections, corrected = _apply_rules(content)
            if not corrections:
                return (
                    "Seu texto está correto! 👏\n\n"
                    f"Continue praticando no nível {level}. Para evoluir, tente escrever frases um pouco "
                    "mais longas e variar o vocabulário."
                )
            lines = [f"**Versão corrigida:** {corrected}", "", "**Explicações:**"]
            for item in corrections:
                lines.append(
                    f"- `{item['original']}` → `{item['suggestion']}`: {item['explanation']}"
                )
            return "\n".join(lines) + weak_note

        lowered = content.lower()
        if "do" in lowered and "does" in lowered:
            return (
                "**Do x Does**\n\n"
                "Usamos **do** com I, you, we, they e **does** com he, she, it. Em perguntas e negativas "
                "no Simple Present, o verbo principal fica na forma base.\n\n"
                "- Do you like coffee?\n"
                "- Does she like coffee?\n"
                "- I don't work on Sundays. / He doesn't work on Sundays.\n\n"
                "Agora tente: complete _She ___ (like) tea._"
            )
        if "simple past" in lowered or "passado" in lowered:
            return (
                "**Simple Past**\n\n"
                "O Simple Past descreve ações concluídas no passado. Verbos regulares recebem **-ed** "
                "(play → played) e irregulares têm forma própria (go → went).\n\n"
                "- I studied English yesterday.\n"
                "- She went to school by bus.\n"
                "- Negativa: I didn't go. / Pergunta: Did you go?\n\n"
                "Tente escrever uma frase sobre o que você fez ontem."
            )
        if mode == "exercicios":
            return (
                f"Vamos praticar! Criei uma sugestão para o nível {level}:\n\n"
                "1. Complete: _He ___ (go) to work by car._\n"
                "2. Traduza: _Eu estudo inglês todos os dias._\n\n"
                "Responda quando quiser que eu corrija."
            )
        return (
            f"Ótima pergunta! No nível {level}, o mais importante é usar exemplos simples e praticar "
            "pouco a pouco.\n\n"
            "Estrutura básica da frase em inglês: **sujeito + verbo + complemento**.\n"
            "- I study English every day.\n"
            "- She likes music.\n"
            "- They play soccer on Sundays.\n\n"
            "Quer que eu monte alguns exercícios sobre o tema que você está estudando?"
            + weak_note
        )

    # -------------------------------------------------------------- conversation
    def _task_conversation_reply(self, payload: dict[str, Any]) -> str:
        scenario = payload.get("scenario") or {}
        messages = payload.get("messages") or []
        user_turns = [m for m in messages if m.get("role") == "user"]
        turn = len(user_turns)
        role = str(scenario.get("aiRole", "assistant")).lower()
        replies = [
            "That sounds great! Could you tell me a little more about that?",
            "I see, thank you. And what would you like to do next?",
            "That's interesting! Can you tell me why?",
            "Of course. Is there anything else I can help you with?",
        ]
        if "restaurant" in role or "waiter" in role:
            replies = [
                "Good evening! Welcome. What would you like to drink to start?",
                "Excellent choice. And for your main course?",
                "Would you like anything for dessert?",
                "Thank you! I hope you enjoy your meal. Anything else?",
            ]
        return replies[turn % len(replies)]

    def _task_conversation_evaluate(self, payload: dict[str, Any]) -> dict[str, Any]:
        messages = payload.get("messages") or []
        user_texts = [str(m.get("content", "")) for m in messages if m.get("role") == "user"]
        joined = " ".join(user_texts)
        corrections = _apply_rules(joined)[0] if joined else []
        words = len(re.findall(r"[A-Za-zÀ-ÿ']+", joined))
        word_count = max(1, words)
        grammar = _clamp(88 - 10 * len(corrections))
        vocabulary = _clamp(60 + min(30, word_count * 2))
        construction = _clamp(80 - 6 * len(corrections) + (5 if word_count > 25 else 0))
        issues: list[str] = []
        if len(user_texts) == 0:
            communication = 0
            issues.append("Nenhuma mensagem foi enviada durante a conversa.")
        else:
            communication = _clamp(70 + min(20, len(user_texts) * 5))
            if word_count / len(user_texts) < 3:
                communication = _clamp(communication - 15)
                issues.append("As respostas foram muito curtas; tente desenvolver um pouco mais cada fala.")
        overall = int(round((grammar + vocabulary + construction + communication) / 4))
        return {
            "grammarScore": grammar,
            "vocabularyScore": vocabulary,
            "sentenceConstructionScore": construction,
            "communicationScore": communication,
            "overallScore": overall,
            "cefrEstimate": payload.get("level", "A1"),
            "strengths": ["Você manteve a conversa em inglês e participou das interações."]
            if user_texts
            else [],
            "grammarErrors": [
                {
                    "original": item["original"],
                    "correction": item["suggestion"],
                    "explanation": item["explanation"],
                }
                for item in corrections
            ],
            "communicationIssues": issues,
            "suggestions": ["Continue praticando diálogos curtos todos os dias."],
            "summary": "Boa participação! Revise os erros gramaticais indicados e siga praticando a fluidez.",
        }

    # ------------------------------------------------------------------ writing
    def _task_writing_evaluate(self, payload: dict[str, Any]) -> dict[str, Any]:
        content = str(payload.get("content", "")).strip()
        corrections, corrected = _apply_rules(content)
        words = len(re.findall(r"[A-Za-zÀ-ÿ']+", content))
        sentences = [s for s in re.split(r"[.!?]+", content) if s.strip()]
        penalty = 8 * len(corrections)
        grammar = _clamp(86 - penalty)
        vocabulary = _clamp(65 + min(25, words))
        spelling = _clamp(90 - 4 * sum(1 for c in corrections if c["category"] == "spelling"))
        structure = _clamp(70 + min(20, len(sentences) * 4) - penalty // 2)
        clarity = _clamp(75 + min(15, words // 5) - penalty // 2)
        overall = int(round((grammar + vocabulary + spelling + structure + clarity) / 5))
        suggestions = ["Continue escrevendo pequenos textos diariamente para ganhar fluência."]
        if len(sentences) < 2:
            suggestions.append("Tente dividir suas ideias em mais de uma frase para melhorar a estrutura.")
        if len(corrections) > 0:
            suggestions.append("Releia o texto procurando concordância na terceira pessoa do singular.")
        return {
            "grammarScore": grammar,
            "vocabularyScore": vocabulary,
            "spellingScore": spelling,
            "structureScore": structure,
            "clarityScore": clarity,
            "overallScore": overall,
            "correctedText": corrected,
            "corrections": corrections,
            "suggestions": suggestions,
            "summary": "Bom trabalho! Seu texto comunica a ideia principal; ajuste os pontos indicados para evoluir."
            if content
            else "Envie um texto para receber a avaliação.",
        }

    # ----------------------------------------------------------------- exercises
    def _task_generate_exercises(self, payload: dict[str, Any]) -> dict[str, Any]:
        topic = str(payload.get("topic") or "").lower()
        count = int(payload.get("count") or 5)
        bank: list[dict[str, Any]] = []
        if "past" in topic:
            bank.extend(_TOPIC_TEMPLATES["simple_past"])
        if "present perfect" not in topic and ("present" in topic or "presente" in topic):
            bank.extend(_TOPIC_TEMPLATES["simple_present"])
        if "be" in topic or "verbo to be" in topic:
            bank.extend(_TOPIC_TEMPLATES["verb_to_be"])
        bank.extend(_GENERIC_BANK)
        result: list[dict[str, Any]] = []
        for item in bank:
            if len(result) >= count:
                break
            exercise = {**item}
            exercise.setdefault("difficulty", "medium")
            exercise.setdefault("topic", payload.get("topic") or "general")
            result.append(exercise)
        return {"exercises": result[:count]}

    # ------------------------------------------------------------------- reading
    def _task_adapt_reading(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {
            "title": payload.get("title", "Reading"),
            "paragraphs": payload.get("paragraphs", []),
            "glossary": payload.get("glossary", []),
            "summary": f"Texto adaptado para o nível {payload.get('level', 'A1')}.",
        }
