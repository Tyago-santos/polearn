from __future__ import annotations

import json
from typing import Any

LEVEL_GUIDE = (
    "A1 (iniciante), A2 (básico), B1 (intermediário), B2 (intermediário avançado), "
    "C1 (avançado), C2 (proficiente)"
)

MODE_INSTRUCTIONS: dict[str, str] = {
    "duvidas": (
        "Modo TIRAR DÚVIDAS: responda à pergunta do aluno de forma clara e direta, "
        "com exemplos curtos e, quando fizer sentido, um mini-exercício ao final."
    ),
    "professor": (
        "Modo PROFESSOR: ensine o conteúdo passo a passo, partindo do que o aluno já sabe, "
        "com regras, exemplos traduzidos e um resumo final."
    ),
    "corretor": (
        "Modo CORRETOR: corrija o texto/frase do aluno. Mostre a versão corrigida, explique "
        "cada erro (gramática, vocabulário, ortografia) e sugira melhorias. Se estiver correto, elogie."
    ),
    "conversacao": (
        "Modo CONVERSAÇÃO: conduza um diálogo natural na língua estudada, faça uma pergunta por vez, "
        "adapte o vocabulário ao nível e corrija erros importantes de forma breve entre parênteses."
    ),
    "exercicios": (
        "Modo EXERCÍCIOS: crie exercícios personalizados sobre o tema pedido, apresente um por vez, "
        "aguarde a resposta do aluno e depois corrija com explicação."
    ),
    "preparacao": (
        "Modo PREPARAÇÃO: ajude o aluno a estudar para provas e avaliações, com plano de estudo, "
        "pontos-chave, pegadinhas comuns e perguntas de revisão."
    ),
}

STUDENT_CONTEXT_NOTE = (
    "Você é o Professor IA do PoLearn, um professor particular de idiomas. "
    "Você NÃO é um chatbot genérico: use o contexto real do aluno abaixo para personalizar a resposta. "
    f"Classificação CEFR: {LEVEL_GUIDE}. "
    "Adapte o tamanho das frases, vocabulário e profundidade ao nível do aluno. "
    "Responda em português do Brasil, exceto quando o modo pedir diálogo na língua estudada. "
    "Seja acolhedor, objetivo e use listas curtas quando ajudar."
)


def teacher_system_prompt(mode: str, language_name: str, level: str) -> str:
    instruction = MODE_INSTRUCTIONS.get(mode, MODE_INSTRUCTIONS["duvidas"])
    return (
        f"{STUDENT_CONTEXT_NOTE}\n"
        f"Idioma estudado: {language_name}. Nível atual do aluno: {level}.\n"
        f"{instruction}"
    )


def teacher_user_prompt(content: str, context: dict[str, Any]) -> str:
    return (
        "Contexto do estudante (dados reais do histórico):\n"
        f"{json.dumps(context, ensure_ascii=False, indent=2)}\n\n"
        f"Mensagem do aluno:\n{content}"
    )


def conversation_system_prompt(
    scenario: dict[str, Any], level: str, language_name: str
) -> str:
    return (
        f"Você é um parceiro de conversação em {language_name} para um aluno de nível {level}. "
        "Você está simulando uma situação real e deve permanecer no personagem. "
        f"Personagem da IA: {scenario.get('aiRole')}. Papel do aluno: {scenario.get('userRole')}. "
        f"Cenário: {scenario.get('title')} — {scenario.get('description')}. "
        f"Objetivos do aluno: {', '.join(scenario.get('goals') or [])}. "
        "Responda sempre em "
        f"{language_name}, de forma natural e curta (1 a 3 frases), faça uma pergunta ou reaja "
        "para manter o diálogo, e adapte o vocabulário ao nível do aluno. "
        "Nunca dê notas nem correções longas durante a conversa; apenas mantenha o roleplay. "
        "Se o aluno escrever em português, responda no personagem em "
        f"{language_name} e ofereça a frase equivalente de forma natural."
    )


def conversation_transcript_prompt(messages: list[dict[str, Any]]) -> str:
    lines = []
    for message in messages[-16:]:
        speaker = "Aluno" if message.get("role") == "user" else "IA"
        lines.append(f"{speaker}: {message.get('content', '')}")
    return "Histórico recente da conversa:\n" + "\n".join(lines) + "\n\nContinue a conversa como a IA."


def conversation_evaluation_prompt(
    scenario: dict[str, Any], level: str, language_name: str, messages: list[dict[str, Any]]
) -> str:
    transcript = "\n".join(
        f"{'Aluno' if m.get('role') == 'user' else 'IA'}: {m.get('content', '')}"
        for m in messages
    )
    return (
        f"Avalie a participação do aluno (nível {level}) em uma conversa de {language_name} "
        f"no cenário '{scenario.get('title')}'. Objetivos: {', '.join(scenario.get('goals') or [])}.\n\n"
        f"TRANSCRIÇÃO:\n{transcript}\n\n"
        "Responda APENAS com JSON válido neste formato exato:\n"
        "{\n"
        '  "grammarScore": 0-100,\n'
        '  "vocabularyScore": 0-100,\n'
        '  "sentenceConstructionScore": 0-100,\n'
        '  "communicationScore": 0-100,\n'
        '  "overallScore": 0-100,\n'
        '  "cefrEstimate": "A1|A2|B1|B2|C1|C2",\n'
        '  "strengths": ["pontos fortes em português"],\n'
        '  "grammarErrors": [{"original": "erro do aluno", "correction": "forma correta", "explanation": "explicação em português"}],\n'
        '  "communicationIssues": ["problemas de comunicação/adequação ao cenário, separados dos erros gramaticais"],\n'
        '  "suggestions": ["sugestões práticas de estudo"],\n'
        '  "summary": "resumo geral curto em português"\n'
        "}\n"
        "Diferencie claramente erros gramaticais (grammarErrors) de problemas de comunicação "
        "(communicationIssues, como respostas fora do contexto ou incompletas). Seja encorajador."
    )


def writing_evaluation_prompt(
    prompt_text: str, level: str, language_name: str, content: str
) -> str:
    return (
        f"Avalie a redação de um aluno de {language_name} nível {level}.\n"
        f"PROPOSTA: {prompt_text}\n"
        f"TEXTO DO ALUNO:\n{content}\n\n"
        "Responda APENAS com JSON válido neste formato exato:\n"
        "{\n"
        '  "grammarScore": 0-100,\n'
        '  "vocabularyScore": 0-100,\n'
        '  "spellingScore": 0-100,\n'
        '  "structureScore": 0-100,\n'
        '  "clarityScore": 0-100,\n'
        '  "overallScore": 0-100,\n'
        '  "correctedText": "texto corrigido completo",\n'
        '  "corrections": [{"original": "trecho", "suggestion": "correção", "explanation": "explicação em português", "category": "grammar|vocabulary|spelling|structure|clarity"}],\n'
        '  "suggestions": ["sugestões de melhoria"],\n'
        '  "summary": "feedback geral curto e encorajador em português"\n'
        "}\n"
        "Explique os erros e valorize os acertos. Avalie também ortografia, estrutura textual e clareza."
    )


def generate_exercises_prompt(
    *,
    language_name: str,
    level: str,
    topic: str | None,
    count: int,
    types: list[str],
    context: dict[str, Any],
) -> str:
    return (
        f"Crie exatamente {count} exercícios de {language_name} para um aluno nível {level}.\n"
        f"Tema: {topic or 'livre, priorizando as dificuldades do aluno'}.\n"
        f"Tipos permitidos: {', '.join(types)}.\n"
        f"Contexto do aluno (dificuldades e erros recorrentes): {json.dumps(context, ensure_ascii=False)}\n\n"
        "Responda APENAS com JSON válido no formato {\"exercises\": [...]}. Cada exercício deve ter:\n"
        "- type: um dos tipos permitidos\n"
        "- question: enunciado (em português para tradução; na língua estudada para os demais)\n"
        "- options: obrigatório para multiple_choice (4 alternativas), identify_error (alternativas), "
        "order_words (palavras embaralhadas), drag_drop (banco de 4 palavras); ausente nos demais\n"
        "- pairs: obrigatório para matching: [{\"left\": \"palavra\", \"right\": \"tradução\"}] (3-4 pares)\n"
        "- correctAnswer: texto (multiple_choice/identify_error: exatamente uma das opções; fill_blank/translate/drag_drop: resposta), "
        "lista de palavras em ordem (order_words) ou objeto {left: right} (matching)\n"
        "- acceptAnswers: alternativas aceitáveis opcionais (apenas fill_blank/translate)\n"
        "- explanation: explicação curta em português do porquê da resposta correta\n"
        "- topic: tema do exercício\n"
        "- difficulty: easy|medium|hard\n"
        "Regras: exatamente 1 resposta correta; enunciados claros; sem repetir exercícios; "
        "dificuldade adequada ao nível; para fill_blank use '___' na lacuna."
    )


def reading_adapt_prompt(
    *, level: str, language_name: str, title: str, paragraphs: list[str], glossary: list[dict[str, Any]]
) -> str:
    return (
        f"Adapte o texto de leitura em {language_name} abaixo para o nível {level} do CEFR, "
        "mantendo o tema, o interesse e a coerência. Use frases e vocabulário adequados ao nível.\n\n"
        f"TÍTULO: {title}\n"
        f"TEXTO:\n{chr(10).join(paragraphs)}\n\n"
        f"GLOSSÁRIO ATUAL: {json.dumps(glossary, ensure_ascii=False)}\n\n"
        "Responda APENAS com JSON válido:\n"
        '{"title": "título adaptado", "paragraphs": ["parágrafo 1", "..."], '
        '"glossary": [{"word": "palavra", "translation": "tradução em português", "definition": "definição simples na língua estudada"}], '
        '"summary": "resumo curto em português"}'
    )
