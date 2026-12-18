from __future__ import annotations

from app.content.lessons import LESSONS

_LESSON_BY_ID = {lesson["id"]: lesson for lesson in LESSONS}
EXERCISES: list[dict] = []


def ex(
    lesson_id: str,
    suffix: str,
    type_: str,
    question: str,
    correct: str | list | dict,
    explanation: str,
    *,
    options: list[str] | None = None,
    accept: list[str] | None = None,
    pairs: list[tuple[str, str]] | None = None,
    difficulty: str = "medium",
) -> None:
    lesson = _LESSON_BY_ID[lesson_id]
    item: dict = {
        "id": f"{lesson_id}-{suffix}",
        "lessonId": lesson_id,
        "languageId": lesson["languageId"],
        "level": lesson["level"],
        "topic": lesson["topic"],
        "type": type_,
        "question": question,
        "correctAnswer": correct,
        "explanation": explanation,
        "difficulty": difficulty,
        "points": 10,
        "source": "seed",
    }
    if options is not None:
        item["options"] = options
    if accept:
        item["acceptAnswers"] = accept
    if pairs:
        item["pairs"] = [{"left": left, "right": right} for left, right in pairs]
    EXERCISES.append(item)


# ============================================================== ENGLISH A1
# 1. Introductions
ex("en-a1-introductions", "1", "multiple_choice", "Choose the correct option to introduce yourself: '___ name is Ana.'",
   "My", "Para dizer 'Meu nome é Ana', usamos o possessivo 'My': My name is Ana.",
   options=["My", "I", "Me", "Mine"], difficulty="easy")
ex("en-a1-introductions", "2", "fill_blank", "Complete: 'I am ___ Brazil.'",
   "from", "Usamos 'from' para indicar origem: I am from Brazil.",
   difficulty="easy")
ex("en-a1-introductions", "3", "translate", "Traduza para o inglês: 'Prazer em conhecê-lo.'",
   "Nice to meet you.", "A expressão usada ao conhecer alguém é 'Nice to meet you'.",
   accept=["Nice to meet you"], difficulty="easy")
ex("en-a1-introductions", "4", "order_words", "Coloque as palavras na ordem correta.",
   ["Where", "are", "you", "from"], "A pergunta correta é 'Where are you from?': pronome interrogativo + verbo to be + sujeito.",
   options=["from", "you", "Where", "are"])

# 2. Greetings
ex("en-a1-greetings", "1", "multiple_choice", "It is 8 a.m. What is the best greeting?",
   "Good morning", "Até o meio-dia usamos 'Good morning'.",
   options=["Good night", "Good morning", "Good evening", "Goodbye"], difficulty="easy")
ex("en-a1-greetings", "2", "multiple_choice", "Someone asks: 'How are you?' Choose the best answer.",
   "I'm fine, thank you.", "A resposta adequada é 'I'm fine, thank you.'",
   options=["I'm fine, thank you.", "My name is John.", "I am twenty.", "See you later."], difficulty="easy")
ex("en-a1-greetings", "3", "identify_error", "Qual palavra deixa a frase incorreta? 'She say good night when she goes to bed.'",
   "say", "O correto é 'says': She says good night... (terceira pessoa do singular recebe -s).",
   options=["She", "say", "good night", "goes"], difficulty="medium")
ex("en-a1-greetings", "4", "drag_drop", "Complete a despedida: 'See you ___!'",
   "later", "A expressão correta é 'See you later!' (até mais).",
   options=["later", "morning", "night", "hello"], difficulty="easy")

# 3. Numbers
ex("en-a1-numbers", "1", "multiple_choice", "What is the number 15 in English?",
   "fifteen", "15 em inglês é 'fifteen'.",
   options=["fifty", "fifteen", "five", "fourteen"], difficulty="easy")
ex("en-a1-numbers", "2", "multiple_choice", "Which number comes after twenty-nine?",
   "thirty", "Depois de twenty-nine vem thirty (30).",
   options=["twenty-ten", "thirty", "twenty", "forty"], difficulty="easy")
ex("en-a1-numbers", "3", "fill_blank", "Write the number 12 in English: 'I have ___ apples.'",
   "twelve", "12 em inglês é 'twelve'.",
   difficulty="easy")
ex("en-a1-numbers", "4", "translate", "Traduza para o inglês: 'Eu tenho vinte anos.'",
   "I am twenty years old.", "Para idade usamos o verbo to be: I am twenty years old.",
   accept=["I am 20 years old.", "I'm twenty years old.", "I'm 20 years old."])

# 4. Colors
ex("en-a1-colors", "1", "matching", "Relacione cada cor com a tradução em português.",
   {"red": "vermelho", "blue": "azul", "green": "verde", "yellow": "amarelo"},
   "Cores básicas: red, blue, green, yellow.",
   pairs=[("red", "vermelho"), ("blue", "azul"), ("green", "verde"), ("yellow", "amarelo")], difficulty="easy")
ex("en-a1-colors", "2", "multiple_choice", "Choose the correct sentence.",
   "She has a red dress.", "Em inglês o adjetivo de cor vem antes do substantivo: a red dress.",
   options=["She has a dress red.", "She has a red dress.", "She has red a dress.", "She has dress a red."], difficulty="easy")
ex("en-a1-colors", "3", "fill_blank", "Complete: 'The sky is ___.'",
   "blue", "O céu é azul: The sky is blue.", difficulty="easy")
ex("en-a1-colors", "4", "drag_drop", "Complete a pergunta: 'What ___ is your car?'",
   "color", "Perguntamos a cor com 'What color is...?''",
   options=["color", "name", "old", "from"], difficulty="easy")

# 5. Family
ex("en-a1-family", "1", "multiple_choice", "My mother's brother is my ___.",
   "uncle", "O irmão da sua mãe é seu tio: uncle.",
   options=["aunt", "cousin", "uncle", "grandfather"], difficulty="easy")
ex("en-a1-family", "2", "multiple_choice", "Choose the correct sentence.",
   "She has two brothers.", "Com she usamos has: She has two brothers.",
   options=["She have two brothers.", "She has two brothers.", "She is two brothers.", "She has two brother."], difficulty="easy")
ex("en-a1-family", "3", "fill_blank", "Complete: 'This is my sister___ car.' (o carro da minha irmã)",
   "'s", "Usamos apóstrofo + s para indicar posse: my sister's car.", difficulty="medium")
ex("en-a1-family", "4", "translate", "Traduza para o inglês: 'Eu tenho uma irmã.'",
   "I have one sister.", "Com I usamos have: I have one sister (ou 'a sister').",
   accept=["I have a sister.", "I have one sister"], difficulty="easy")

# 6. Verb to be
ex("en-a1-verb-to-be", "1", "multiple_choice", "Choose the correct option: 'They ___ my friends.'",
   "are", "Com they usamos are: They are my friends.",
   options=["am", "is", "are", "be"], difficulty="easy")
ex("en-a1-verb-to-be", "2", "drag_drop", "Complete: 'She ___ my teacher.'",
   "is", "Com she usamos is: She is my teacher.",
   options=["am", "is", "are", "be"], difficulty="easy")
ex("en-a1-verb-to-be", "3", "multiple_choice", "Choose the correct negative form.",
   "He isn't at home.", "A negativa de 'He is' é 'He isn't' (is not).",
   options=["He aren't at home.", "He isn't at home.", "He not is at home.", "He don't at home."], difficulty="easy")
ex("en-a1-verb-to-be", "4", "order_words", "Coloque as palavras na ordem correta para formar uma pergunta.",
   ["Are", "you", "a", "student"], "Pergunta com verbo to be: verbo + sujeito + complemento: Are you a student?",
   options=["student", "Are", "a", "you"])

# 7. Pronouns
ex("en-a1-pronouns", "1", "multiple_choice", "___ is my sister. She is a doctor.",
   "She", "Para uma mulher usamos o pronome sujeito 'She'.",
   options=["He", "It", "She", "They"], difficulty="easy")
ex("en-a1-pronouns", "2", "multiple_choice", "I see ___ every day. (them = eles)",
   "them", "O pronome objeto de 'they' é 'them'.",
   options=["they", "them", "their", "theirs"], difficulty="medium")
ex("en-a1-pronouns", "3", "fill_blank", "Complete com o pronome sujeito para 'Maria e João': '___ are students.'",
   "They", "Maria e João = they. O verbo are concorda com they.", difficulty="easy")
ex("en-a1-pronouns", "4", "identify_error", "Qual palavra está incorreta? 'Me is a student.'",
   "Me", "O pronome sujeito correto é 'I': I am a student.",
   options=["Me", "is", "a", "student"], difficulty="medium")

# 8. Simple Present
ex("en-a1-simple-present", "1", "multiple_choice", "Choose the correct option: 'He ___ coffee every morning.'",
   "drinks", "Com he no Simple Present o verbo recebe -s: drinks.",
   options=["drink", "drinks", "drinking", "drank"], difficulty="easy")
ex("en-a1-simple-present", "2", "multiple_choice", "Choose the correct question.",
   "Does she like pizza?", "Com does, o verbo principal fica na forma base: Does she like...?",
   options=["Does she likes pizza?", "Do she like pizza?", "Does she like pizza?", "Is she like pizza?"], difficulty="medium")
ex("en-a1-simple-present", "3", "identify_error", "Qual palavra está incorreta? 'She go to school every day.'",
   "go", "Com 'she' usamos 'goes': She goes to school every day.",
   options=["She", "go", "to", "school"], difficulty="easy")
ex("en-a1-simple-present", "4", "translate", "Traduza para o inglês: 'Eles jogam futebol aos domingos.'",
   "They play soccer on Sundays.", "Com they o verbo fica na forma base: They play soccer on Sundays.",
   accept=["They play football on Sundays."])

# ============================================================== ENGLISH A2
# Simple Past
ex("en-a2-simple-past", "1", "multiple_choice", "She ___ to school yesterday.",
   "went", "Com 'yesterday' usamos o Simple Past. O passado de go é went.",
   options=["go", "goes", "went", "going"], difficulty="easy")
ex("en-a2-simple-past", "2", "fill_blank", "Complete no Simple Past: 'They ___ (play) soccer last Sunday.'",
   "played", "Verbo regular no Simple Past recebe -ed: play → played.", difficulty="easy")
ex("en-a2-simple-past", "3", "multiple_choice", "Choose the correct sentence.",
   "I didn't go to the party.", "Depois de didn't usamos o verbo na forma base: didn't go.",
   options=["I didn't went to the party.", "I didn't go to the party.", "I don't went to the party.", "I not go to the party."], difficulty="medium")
ex("en-a2-simple-past", "4", "identify_error", "Qual palavra está incorreta? 'Did you saw the movie last night?'",
   "saw", "Depois do auxiliar did usamos o verbo base: Did you see the movie...?",
   options=["Did", "you", "saw", "last night"], difficulty="medium")
ex("en-a2-simple-past", "5", "translate", "Traduza para o inglês: 'Eu estudei inglês ontem.'",
   "I studied English yesterday.", "Simple Past regular: study → studied. I studied English yesterday.",
   accept=["I studied English yesterday"], difficulty="medium")

# Present Continuous
ex("en-a2-present-continuous", "1", "multiple_choice", "Look! She ___ TV right now.",
   "is watching", "Ação acontecendo agora: is + verbo -ing.",
   options=["watch", "watches", "is watching", "watched"], difficulty="easy")
ex("en-a2-present-continuous", "2", "fill_blank", "Complete com o verbo entre parênteses: 'They ___ (play) soccer at the moment.'",
   "are playing", "Com they usamos are + playing.", difficulty="easy")
ex("en-a2-present-continuous", "3", "multiple_choice", "Choose the correct sentence about a routine (not now).",
   "I study English every day.", "Para rotinas usamos o Simple Present: I study English every day.",
   options=["I am studying English every day.", "I study English every day.", "I studying English every day.", "I am study English every day."], difficulty="medium")
ex("en-a2-present-continuous", "4", "order_words", "Coloque as palavras na ordem correta.",
   ["What", "are", "you", "doing"], "Pergunta no Present Continuous: What are you doing?",
   options=["doing", "you", "What", "are"])

# Comparatives
ex("en-a2-comparatives", "1", "multiple_choice", "My car is ___ than yours.",
   "faster", "Adjetivo curto no comparativo: fast → faster than.",
   options=["fast", "faster", "fastest", "more fast"], difficulty="easy")
ex("en-a2-comparatives", "2", "multiple_choice", "Choose the correct sentence.",
   "This is the most interesting book in the class.", "Adjetivo longo no superlativo: the most + adjetivo.",
   options=["This is the most interesting book in the class.", "This is the interestingest book in the class.", "This is more interesting book in the class.", "This is the more interesting book in the class."], difficulty="medium")
ex("en-a2-comparatives", "3", "fill_blank", "Complete com o comparativo de 'good': 'Her English is ___ than mine.'",
   "better", "O comparativo irregular de good é better.", difficulty="medium")
ex("en-a2-comparatives", "4", "translate", "Traduza para o inglês: 'Ela é mais alta que o irmão dela.'",
   "She is taller than her brother.", "Comparativo de tall: taller than.",
   accept=["She's taller than her brother."])

# ============================================================== ENGLISH B1
# Present Perfect
ex("en-b1-present-perfect", "1", "multiple_choice", "I ___ never been to Japan.",
   "have", "Com I usamos have + particípio: I have never been to Japan.",
   options=["has", "have", "am", "did"], difficulty="easy")
ex("en-b1-present-perfect", "2", "fill_blank", "Complete com since ou for: 'She has lived here ___ 2021.'",
   "since", "'Since' marca o ponto de início (2021); 'for' indica duração.",
   accept=["since 2021"], difficulty="medium")
ex("en-b1-present-perfect", "3", "multiple_choice", "Choose the correct sentence to describe a life experience.",
   "I have visited Paris.", "Para experiências de vida sem tempo específico usamos o Present Perfect.",
   options=["I have visited Paris last year.", "I visited Paris since 2020.", "I have visited Paris.", "I am visiting Paris yesterday."], difficulty="medium")
ex("en-b1-present-perfect", "4", "identify_error", "Qual parte está incorreta? 'She has went to the supermarket.'",
   "went", "O particípio de go é 'gone': She has gone to the supermarket.",
   options=["She", "has", "went", "to the supermarket"], difficulty="medium")

# First Conditional
ex("en-b1-first-conditional", "1", "multiple_choice", "If it ___, I will stay at home.",
   "rains", "Depois de 'if' usamos o presente simples: If it rains, I will stay at home.",
   options=["will rain", "rains", "rained", "is raining"], difficulty="easy")
ex("en-b1-first-conditional", "2", "multiple_choice", "Choose the correct sentence.",
   "If you study, you will pass the exam.", "Estrutura: if + presente, will + verbo base.",
   options=["If you will study, you pass the exam.", "If you study, you will pass the exam.", "If you studied, you will pass the exam.", "If you study, you pass will the exam."], difficulty="medium")
ex("en-b1-first-conditional", "3", "fill_blank", "Complete: 'I will call you if I ___ (need) help.'",
   "need", "Depois de if usamos o presente simples: if I need help.", difficulty="medium")
ex("en-b1-first-conditional", "4", "order_words", "Coloque as palavras na ordem correta.",
   ["If", "she", "hurries", "she", "will", "arrive", "on time"], "Oração com if primeiro, seguida de vírgula e will + verbo base.",
   options=["will", "If", "arrive", "hurries", "she", "she", "on time"], difficulty="hard")

# ============================================================== ENGLISH B2
# Second Conditional
ex("en-b2-second-conditional", "1", "multiple_choice", "If I ___ rich, I would travel the world.",
   "were", "No Second Conditional usamos o passado; com to be, 'were' para todas as pessoas: If I were rich...",
   options=["am", "is", "were", "will be"], difficulty="medium")
ex("en-b2-second-conditional", "2", "multiple_choice", "Choose the correct sentence.",
   "If I had more time, I would learn another language.", "Estrutura: if + past simple, would + verbo base.",
   options=["If I have more time, I would learn another language.", "If I had more time, I will learn another language.", "If I had more time, I would learn another language.", "If I would have more time, I learned another language."], difficulty="medium")
ex("en-b2-second-conditional", "3", "fill_blank", "Complete: 'If I were you, I ___ (study) more.'",
   "would study", "Na consequência do Second Conditional usamos would + verbo base.", difficulty="medium")
ex("en-b2-second-conditional", "4", "translate", "Traduza para o inglês: 'Se eu tivesse um carro, iria à praia.'",
   "If I had a car, I would go to the beach.", "Hipótese no presente: If + past simple, would + verbo base.",
   accept=["If I had a car I would go to the beach."], difficulty="hard")

# Passive Voice
ex("en-b2-passive-voice", "1", "multiple_choice", "The letter ___ yesterday.",
   "was sent", "Passiva no Simple Past: was/were + particípio: was sent.",
   options=["sent", "was sent", "is sent", "was send"], difficulty="medium")
ex("en-b2-passive-voice", "2", "multiple_choice", "Choose the correct passive sentence.",
   "English is spoken all over the world.", "Passiva no presente: is + past participle.",
   options=["English speaks all over the world.", "English is spoken all over the world.", "English is speaking all over the world.", "English spoken all over the world."], difficulty="medium")
ex("en-b2-passive-voice", "3", "fill_blank", "Complete na voz passiva: 'The bridge ___ (build) in 1990.'",
   "was built", "Passiva no passado de build: was built.", accept=["was built in 1990"], difficulty="medium")
ex("en-b2-passive-voice", "4", "identify_error", "Qual parte está incorreta? 'The house is being paint now.'",
   "paint", "Na passiva contínua usamos being + particípio: is being painted.",
   options=["The house", "is", "being", "paint"], difficulty="hard")

# ============================================================== SPANISH
ex("es-a1-greetings", "1", "multiple_choice", "¿Cómo te ___? — Me llamo Ana.",
   "llamas", "Para perguntar o nome em espanhol: ¿Cómo te llamas?",
   options=["llama", "llamas", "llaman", "llamar"], difficulty="easy")
ex("es-a1-greetings", "2", "translate", "Traduza para o espanhol: 'Muito prazer.'",
   "Mucho gusto.", "A expressão usada ao conhecer alguém é 'Mucho gusto'.",
   accept=["Mucho gusto", "Encantado.", "Encantada.", "Mucho gusto."], difficulty="easy")
ex("es-a1-greetings", "3", "multiple_choice", "Choose the correct greeting at 9 p.m.",
   "Buenas noches.", "À noite usamos 'Buenas noches'.",
   options=["Buenos días.", "Buenas tardes.", "Buenas noches.", "Hasta luego."], difficulty="easy")

ex("es-a1-verbs", "1", "multiple_choice", "Yo ___ de Brasil.",
   "soy", "Para origem usamos ser: Yo soy de Brasil.",
   options=["soy", "estoy", "es", "eres"], difficulty="easy")
ex("es-a1-verbs", "2", "multiple_choice", "Ella ___ en casa.",
   "está", "Para localização usamos estar: Ella está en casa.",
   options=["es", "está", "son", "están"], difficulty="easy")
ex("es-a1-verbs", "3", "fill_blank", "Complete: 'Nosotros ___ amigos.'",
   "somos", "Conjugação de ser: nosotros somos.", difficulty="easy")

# ============================================================== FRENCH
ex("fr-a1-greetings", "1", "multiple_choice", "Comment tu ___ ?",
   "t'appelles", "A pergunta correta é 'Comment tu t'appelles ?' (Como você se chama?).",
   options=["appelles", "t'appelles", "t'appelle", "s'appelle"], difficulty="easy")
ex("fr-a1-greetings", "2", "translate", "Traduza para o francês: 'Olá! Meu nome é Ana.'",
   "Bonjour ! Je m'appelle Ana.", "Je m'appelle = meu nome é.",
   accept=["Bonjour, je m'appelle Ana.", "Salut ! Je m'appelle Ana.", "Bonjour je m'appelle Ana."], difficulty="easy")
ex("fr-a1-greetings", "3", "multiple_choice", "Choisissez la bonne réponse (informal): 'Ça va ?'",
   "Ça va bien, merci.", "A resposta 'Ça va bien, merci' significa 'Estou bem, obrigado(a)'.",
   options=["Au revoir.", "Ça va bien, merci.", "Je m'appelle Paul.", "Bonsoir."], difficulty="easy")

ex("fr-a1-articles", "1", "multiple_choice", "___ maison est grande.",
   "La", "Maison é um substantivo feminino: la maison.",
   options=["Le", "La", "Les", "L'"], difficulty="easy")
ex("fr-a1-articles", "2", "multiple_choice", "___ école est grande.",
   "L'", "Antes de vogal usamos l': l'école.",
   options=["Le", "La", "Les", "L'"], difficulty="easy")
ex("fr-a1-articles", "3", "fill_blank", "Complete com o artigo definido plural: '___ enfants jouent dans le parc.'",
   "Les", "O plural definido é 'les'.", difficulty="easy")

# ============================================================== GERMAN
ex("de-a1-greetings", "1", "multiple_choice", "Wie ___ du? — Ich heiße Max.",
   "heißt", "Pergunta pelo nome em alemão: Wie heißt du?",
   options=["heiße", "heißt", "heissen", "bin"], difficulty="easy")
ex("de-a1-greetings", "2", "translate", "Traduza para o alemão: 'Eu venho do Brasil.'",
   "Ich komme aus Brasilien.", "Origem com aus: Ich komme aus Brasilien.",
   accept=["Ich komme aus Brasilien"], difficulty="easy")
ex("de-a1-greetings", "3", "multiple_choice", "Qual é a saudação formal usada durante o dia?",
   "Guten Tag", "Guten Tag é a saudação formal usada durante o dia.",
   options=["Tschüss", "Guten Tag", "Gute Nacht", "Hallo"], difficulty="easy")

ex("de-a1-verbs", "1", "multiple_choice", "Ich ___ Student.",
   "bin", "Conjugação de sein: ich bin.",
   options=["bin", "bist", "ist", "sind"], difficulty="easy")
ex("de-a1-verbs", "2", "multiple_choice", "Wir ___ müde.",
   "sind", "Conjugação de sein: wir sind.",
   options=["bin", "bist", "ist", "sind"], difficulty="easy")
ex("de-a1-verbs", "3", "fill_blank", "Complete: 'Er ___ mein Freund.'",
   "ist", "Conjugação de sein: er ist.", difficulty="easy")

# ============================================================== MANDARIN
ex("zh-a1-greetings", "1", "multiple_choice", "Qual é o significado de '你好' (nǐ hǎo)?",
   "Olá", "'你好' significa 'olá'.",
   options=["Tchau", "Obrigado", "Olá", "Bom dia"], difficulty="easy")
ex("zh-a1-greetings", "2", "multiple_choice", "Como se diz 'meu nome é Ana' em mandarim?",
   "我叫 Ana", "'我叫' (wǒ jiào) significa 'eu me chamo'.",
   options=["我是 Ana", "我叫 Ana", "你好 Ana", "谢谢 Ana"], difficulty="easy")
ex("zh-a1-greetings", "3", "matching", "Relacione cada expressão com seu significado.",
   {"谢谢": "obrigado", "再见": "tchau", "你好": "olá", "早上好": "bom dia"},
   "Essas são saudações e cortesias básicas em mandarim.",
   pairs=[("谢谢", "obrigado"), ("再见", "tchau"), ("你好", "olá"), ("早上好", "bom dia")], difficulty="easy")

# ============================================================== JAPANESE
ex("ja-a1-greetings", "1", "multiple_choice", "Qual é o significado de 'こんにちは' (konnichiwa)?",
   "Olá / boa tarde", "'こんにちは' é uma saudação usada durante o dia.",
   options=["Tchau", "Olá / boa tarde", "Obrigado", "Boa noite"], difficulty="easy")
ex("ja-a1-greetings", "2", "multiple_choice", "Qual frase significa 'Eu sou Ana'?",
   "わたしは Ana です", "'わたしは Ana です' (watashi wa Ana desu) significa 'Eu sou Ana'.",
   options=["わたしは Ana です", "ありがとうございます", "おげんきですか", "はじめまして"], difficulty="easy")
ex("ja-a1-greetings", "3", "matching", "Relacione cada expressão com seu significado.",
   {"ありがとう": "obrigado", "こんばんは": "boa noite", "おはよう": "bom dia", "さようなら": "tchau"},
   "Saudações e cortesias básicas em japonês.",
   pairs=[("ありがとう", "obrigado"), ("こんばんは", "boa noite"), ("おはよう", "bom dia"), ("さようなら", "tchau")], difficulty="easy")

# ============================================================== ARABIC
ex("ar-a1-greetings", "1", "multiple_choice", "Qual é o significado de 'مرحبا' (marhaban)?",
   "Olá", "'مرحبا' significa 'olá'.",
   options=["Tchau", "Olá", "Obrigado", "Boa noite"], difficulty="easy")
ex("ar-a1-greetings", "2", "multiple_choice", "Qual expressão significa 'meu nome é Ana'?",
   "اسمي Ana", "'اسمي' (ismī) significa 'meu nome'.",
   options=["أنا من Ana", "اسمي Ana", "كيف حالك", "مع السلامة"], difficulty="easy")
ex("ar-a1-greetings", "3", "matching", "Relacione cada expressão com seu significado.",
   {"صباح الخير": "bom dia", "شكرا": "obrigado", "مع السلامة": "tchau", "مرحبا": "olá"},
   "Saudações e cortesias básicas em árabe.",
   pairs=[("صباح الخير", "bom dia"), ("شكرا", "obrigado"), ("مع السلامة", "tchau"), ("مرحبا", "olá")], difficulty="easy")

# Ordem sequencial dentro de cada lição
_counter: dict[str, int] = {}
for _item in EXERCISES:
    _counter[_item["lessonId"]] = _counter.get(_item["lessonId"], 0) + 1
    _item["order"] = _counter[_item["lessonId"]]

EXERCISE_IDS = {item["id"] for item in EXERCISES}
