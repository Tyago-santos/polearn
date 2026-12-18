from __future__ import annotations

VOCABULARY: list[dict] = []


def word(
    id_: str,
    language_id: str,
    word_: str,
    translation: str,
    pronunciation: str,
    definition: str,
    examples: list[str],
    category: str,
    level: str,
) -> None:
    VOCABULARY.append(
        {
            "id": id_,
            "languageId": language_id,
            "word": word_,
            "translation": translation,
            "pronunciation": pronunciation,
            "definition": definition,
            "examples": examples,
            "category": category,
            "level": level,
            "status": "published",
        }
    )


# ------------------------------------------------------------------ ENGLISH
word("en-hello", "en", "hello", "olá", "/həˈloʊ/", "A word used to greet someone.",
     ["Hello! How are you?", "She said hello to her teacher."], "Saudações", "A1")
word("en-goodbye", "en", "goodbye", "tchau / adeus", "/ˌɡʊdˈbaɪ/", "A word used when you leave someone.",
     ["Goodbye! See you tomorrow.", "He waved goodbye."], "Saudações", "A1")
word("en-thank-you", "en", "thank you", "obrigado(a)", "/θæŋk juː/", "A polite way to express gratitude.",
     ["Thank you for your help.", "Thank you very much!"], "Saudações", "A1")
word("en-please", "en", "please", "por favor", "/pliːz/", "A polite word used when asking for something.",
     ["Please open the window.", "Can I have some water, please?"], "Saudações", "A1")
word("en-family", "en", "family", "família", "/ˈfæməli/", "A group of people who are related to each other.",
     ["I love my family.", "My family lives in Brazil."], "Família", "A1")
word("en-mother", "en", "mother", "mãe", "/ˈmʌðər/", "A female parent.",
     ["My mother is a teacher.", "Her mother cooks very well."], "Família", "A1")
word("en-father", "en", "father", "pai", "/ˈfɑːðər/", "A male parent.",
     ["My father works in a hospital.", "His father is a doctor."], "Família", "A1")
word("en-sister", "en", "sister", "irmã", "/ˈsɪstər/", "A female sibling.",
     ["My sister is ten years old.", "I have two sisters."], "Família", "A1")
word("en-brother", "en", "brother", "irmão", "/ˈbrʌðər/", "A male sibling.",
     ["Her brother plays soccer.", "This is my brother, Tom."], "Família", "A1")
word("en-friend", "en", "friend", "amigo(a)", "/frend/", "A person you like and know well.",
     ["Ana is my best friend.", "I met my friend at school."], "Cotidiano", "A1")
word("en-house", "en", "house", "casa", "/haʊs/", "A building where people live.",
     ["My house is small.", "They live in a big house."], "Cotidiano", "A1")
word("en-school", "en", "school", "escola", "/skuːl/", "A place where children go to learn.",
     ["I go to school every day.", "The school is near my house."], "Educação", "A1")
word("en-teacher", "en", "teacher", "professor(a)", "/ˈtiːtʃər/", "A person whose job is to teach.",
     ["My English teacher is very kind.", "She is a teacher."], "Educação", "A1")
word("en-student", "en", "student", "estudante / aluno(a)", "/ˈstuːdənt/", "A person who studies at a school or university.",
     ["I am a student.", "The students are in the classroom."], "Educação", "A1")
word("en-water", "en", "water", "água", "/ˈwɔːtər/", "A clear liquid that people drink.",
     ["Can I have a glass of water?", "Drink more water every day."], "Comida", "A1")
word("en-food", "en", "food", "comida", "/fuːd/", "What people eat.",
     ["Brazilian food is delicious.", "We need food for the party."], "Comida", "A1")
word("en-book", "en", "book", "livro", "/bʊk/", "A set of pages with text that you read.",
     ["I am reading a book.", "This book is very interesting."], "Educação", "A1")
word("en-city", "en", "city", "cidade", "/ˈsɪti/", "A large town where many people live.",
     ["São Paulo is a big city.", "I love this city."], "Cotidiano", "A1")
word("en-today", "en", "today", "hoje", "/təˈdeɪ/", "The present day.",
     ["Today is Monday.", "I am studying English today."], "Tempo", "A1")
word("en-tomorrow", "en", "tomorrow", "amanhã", "/təˈmɔːroʊ/", "The day after today.",
     ["See you tomorrow.", "Tomorrow I will go to the beach."], "Tempo", "A1")
word("en-work", "en", "work", "trabalho / trabalhar", "/wɜːrk/", "A job, or to do a job.",
     ["I work from Monday to Friday.", "She loves her work."], "Trabalho", "A1")
word("en-travel", "en", "travel", "viajar", "/ˈtrævəl/", "To go from one place to another.",
     ["I want to travel to Europe.", "They travel every summer."], "Viagem", "A2")
word("en-airport", "en", "airport", "aeroporto", "/ˈerpɔːrt/", "A place where planes arrive and leave.",
     ["We arrived at the airport early.", "The airport is very busy."], "Viagem", "A2")
word("en-hotel", "en", "hotel", "hotel", "/hoʊˈtel/", "A building where people pay to stay when traveling.",
     ["Our hotel is near the beach.", "I booked a hotel for two nights."], "Viagem", "A2")
word("en-restaurant", "en", "restaurant", "restaurante", "/ˈrestərɑːnt/", "A place where you buy and eat meals.",
     ["Let's have dinner at a restaurant.", "This restaurant serves Italian food."], "Comida", "A2")
word("en-menu", "en", "menu", "cardápio", "/ˈmenjuː/", "A list of food and drinks in a restaurant.",
     ["Could I see the menu, please?", "The menu has many options."], "Comida", "A2")
word("en-bill", "en", "bill", "conta", "/bɪl/", "A paper showing how much you must pay.",
     ["Can I have the bill, please?", "We paid the bill together."], "Comida", "A2")
word("en-room", "en", "room", "quarto / sala", "/ruːm/", "A part of a building with walls and a door.",
     ["My room is clean.", "The hotel room has a beautiful view."], "Cotidiano", "A1")
word("en-job", "en", "job", "emprego", "/dʒɑːb/", "Work that you do to earn money.",
     ["She has a new job.", "I am looking for a job."], "Trabalho", "A2")
word("en-interview", "en", "interview", "entrevista", "/ˈɪntərvjuː/", "A meeting where someone asks you questions for a job.",
     ["I have a job interview tomorrow.", "The interview was difficult."], "Trabalho", "A2")
word("en-experience", "en", "experience", "experiência", "/ɪkˈspɪriəns/", "Knowledge or skill gained by doing something.",
     ["Do you have experience with computers?", "The trip was a great experience."], "Trabalho", "B1")
word("en-improve", "en", "improve", "melhorar", "/ɪmˈpruːv/", "To become better or make something better.",
     ["I want to improve my English.", "Practice will improve your pronunciation."], "Educação", "A2")
word("en-habit", "en", "habit", "hábito", "/ˈhæbɪt/", "Something you do regularly.",
     ["Reading every day is a good habit.", "He has a habit of drinking coffee in the morning."], "Cotidiano", "B1")
word("en-hope", "en", "hope", "esperança / esperar", "/hoʊp/", "To want something to happen.",
     ["I hope you have a great day.", "We hope to see you soon."], "Cotidiano", "A2")
word("en-although", "en", "although", "embora / apesar de", "/ɔːlˈðoʊ/", "Used to introduce a contrast.",
     ["Although it was raining, we went out.", "She is happy, although she is tired."], "Cotidiano", "B1")
word("en-achievement", "en", "achievement", "conquista", "/əˈtʃiːvmənt/", "Something good that you succeed in doing.",
     ["Finishing the course was a big achievement.", "Learning a language is a great achievement."], "Trabalho", "B1")

# ------------------------------------------------------------------ SPANISH
es_words = [
    ("hola", "olá", "/ˈola/", "A greeting.", ["¡Hola! ¿Cómo estás?"], "Saudações"),
    ("gracias", "obrigado(a)", "/ˈɡɾasjas/", "A way to express gratitude.", ["Muchas gracias por tu ayuda."], "Saudações"),
    ("familia", "família", "/faˈmilja/", "A group of related people.", ["Mi familia es grande."], "Família"),
    ("casa", "casa", "/ˈkasa/", "A building where people live.", ["Mi casa es pequeña."], "Cotidiano"),
    ("agua", "água", "/ˈaɣwa/", "A clear liquid to drink.", ["Quiero un vaso de agua."], "Comida"),
    ("amigo", "amigo", "/aˈmiɣo/", "A person you like and know well.", ["Carlos es mi amigo."], "Cotidiano"),
]
for index, (word_, translation, pronunciation, definition, examples, category) in enumerate(es_words, 1):
    word(f"es-{index}-{word_}", "es", word_, translation, pronunciation, definition, examples, category, "A1")

# ------------------------------------------------------------------ FRENCH
fr_words = [
    ("bonjour", "olá / bom dia", "/bɔ̃ʒuʁ/", "A greeting used during the day.", ["Bonjour ! Comment ça va ?"], "Saudações"),
    ("merci", "obrigado(a)", "/mɛʁsi/", "A way to express gratitude.", ["Merci beaucoup !"], "Saudações"),
    ("famille", "família", "/famij/", "A group of related people.", ["Ma famille est grande."], "Família"),
    ("maison", "casa", "/mɛzɔ̃/", "A building where people live.", ["Ma maison est petite."], "Cotidiano"),
    ("eau", "água", "/o/", "A clear liquid to drink.", ["Je voudrais de l'eau, s'il vous plaît."], "Comida"),
    ("ami", "amigo", "/ami/", "A person you like and know well.", ["Paul est mon ami."], "Cotidiano"),
]
for index, (word_, translation, pronunciation, definition, examples, category) in enumerate(fr_words, 1):
    word(f"fr-{index}-{word_}", "fr", word_, translation, pronunciation, definition, examples, category, "A1")

# ------------------------------------------------------------------ GERMAN
de_words = [
    ("hallo", "olá", "/ˈhalo/", "An informal greeting.", ["Hallo! Wie geht es dir?"], "Saudações"),
    ("danke", "obrigado(a)", "/ˈdaŋkə/", "A way to express gratitude.", ["Danke schön!"], "Saudações"),
    ("Familie", "família", "/faˈmiːliə/", "A group of related people.", ["Meine Familie ist groß."], "Família"),
    ("Haus", "casa", "/haʊs/", "A building where people live.", ["Das Haus ist klein."], "Cotidiano"),
    ("Wasser", "água", "/ˈvasɐ/", "A clear liquid to drink.", ["Ich möchte ein Glas Wasser."], "Comida"),
    ("Freund", "amigo", "/fʁɔɪnt/", "A person you like and know well.", ["Max ist mein Freund."], "Cotidiano"),
]
for index, (word_, translation, pronunciation, definition, examples, category) in enumerate(de_words, 1):
    word(f"de-{index}-{word_.lower()}", "de", word_, translation, pronunciation, definition, examples, category, "A1")

# ------------------------------------------------------------------ OTHER LANGUAGES (amostra inicial)
word("zh-nihao", "zh", "你好", "olá", "/ni˨˩˦ xɑʊ˨˩˦/", "A common greeting.", ["你好！"], "Saudações", "A1")
word("zh-xiexie", "zh", "谢谢", "obrigado(a)", "/ɕjɛ̂ ɕjɛ̂/", "A way to express gratitude.", ["谢谢你！"], "Saudações", "A1")
word("zh-zaijian", "zh", "再见", "tchau", "/tsaɪ̂ tɕjɛ̂n/", "A farewell.", ["再见！"], "Saudações", "A1")
word("ja-konnichiwa", "ja", "こんにちは", "olá / boa tarde", "/koɲitɕiwa/", "A daytime greeting.", ["こんにちは！"], "Saudações", "A1")
word("ja-arigatou", "ja", "ありがとう", "obrigado(a)", "/aɾiɡatoː/", "A way to express gratitude.", ["ありがとうございます！"], "Saudações", "A1")
word("ja-sayounara", "ja", "さようなら", "tchau", "/sajoːnaɾa/", "A farewell.", ["さようなら！"], "Saudações", "A1")
word("ar-marhaban", "ar", "مرحبا", "olá", "/marħaban/", "A common greeting.", ["مرحبا!"], "Saudações", "A1")
word("ar-shukran", "ar", "شكرا", "obrigado(a)", "/ʃukran/", "A way to express gratitude.", ["شكرا جزيلا!"], "Saudações", "A1")
word("ar-maasalama", "ar", "مع السلامة", "tchau", "/maʕa s-salaːma/", "A farewell.", ["مع السلامة!"], "Saudações", "A1")

VOCABULARY_IDS = {item["id"] for item in VOCABULARY}
