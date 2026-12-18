from __future__ import annotations

LISTENING_ITEMS: list[dict] = [
    {
        "id": "en-a1-coffee-shop",
        "languageId": "en",
        "level": "A1",
        "title": "At the Coffee Shop",
        "description": "Um pedido simples em uma cafeteria.",
        "topic": "Compreensão auditiva",
        "durationSeconds": 35,
        "accent": "American English",
        "audioUrl": None,
        "transcript": (
            "Good morning! Welcome to Sunrise Coffee. What can I get for you today? "
            "Hi, can I have a large coffee and a cheese sandwich, please? "
            "Sure. Anything else? No, that's all. How much is it? It's eight dollars and fifty cents. "
            "Here you go. Thank you! Have a nice day."
        ),
        "questions": [
            {"id": "q1", "question": "What size coffee does the customer order?", "options": ["Small", "Medium", "Large", "Extra large"], "correctAnswer": "Large", "explanation": "O cliente pede 'a large coffee'."},
            {"id": "q2", "question": "What food does the customer order?", "options": ["A cheese sandwich", "A chocolate cake", "A chicken salad", "A croissant"], "correctAnswer": "A cheese sandwich", "explanation": "O cliente pede 'a cheese sandwich'."},
            {"id": "q3", "question": "How much is the order?", "options": ["$5.50", "$8.15", "$8.50", "$18.50"], "correctAnswer": "$8.50", "explanation": "O atendente diz: 'It's eight dollars and fifty cents'."},
        ],
    },
    {
        "id": "en-a1-daily-routine",
        "languageId": "en",
        "level": "A1",
        "title": "A Daily Routine",
        "description": "Uma pessoa descreve sua rotina de segunda a sexta.",
        "topic": "Compreensão auditiva",
        "durationSeconds": 40,
        "accent": "British English",
        "audioUrl": None,
        "transcript": (
            "I usually wake up at six thirty. I have breakfast and then I go to work by bus. "
            "I start work at eight o'clock and I have lunch at noon. "
            "After work, I go to the gym. In the evening, I cook dinner and watch a little TV. "
            "I go to bed at about eleven."
        ),
        "questions": [
            {"id": "q1", "question": "What time does the speaker wake up?", "options": ["6:00", "6:30", "7:30", "8:00"], "correctAnswer": "6:30", "explanation": "A pessoa diz 'I usually wake up at six thirty'."},
            {"id": "q2", "question": "How does the speaker go to work?", "options": ["By car", "By train", "By bus", "On foot"], "correctAnswer": "By bus", "explanation": "Ela vai ao trabalho de ônibus ('by bus')."},
            {"id": "q3", "question": "What does the speaker do after work?", "options": ["Goes to the gym", "Meets friends", "Studies English", "Goes shopping"], "correctAnswer": "Goes to the gym", "explanation": "Depois do trabalho a pessoa vai à academia ('go to the gym')."},
        ],
    },
    {
        "id": "en-a2-weekend-plans",
        "languageId": "en",
        "level": "A2",
        "title": "Weekend Plans",
        "description": "Dois amigos combinam o que fazer no fim de semana.",
        "topic": "Compreensão auditiva",
        "durationSeconds": 45,
        "accent": "American English",
        "audioUrl": None,
        "transcript": (
            "Hey, Mark! What are you doing this weekend? "
            "On Saturday morning, I'm going to help my sister move to her new apartment. "
            "In the afternoon, we're going to have lunch at that new Italian restaurant. Do you want to come? "
            "I'd love to! But I have to study for my English test on Sunday evening. "
            "No problem. Why don't you join us for lunch and then study at my place? "
            "That sounds great. See you on Saturday at one."
        ),
        "questions": [
            {"id": "q1", "question": "What is Mark going to do on Saturday morning?", "options": ["Study for a test", "Help his sister move", "Have lunch at a restaurant", "Play soccer"], "correctAnswer": "Help his sister move", "explanation": "Mark diz que vai ajudar a irmã a se mudar para o novo apartamento."},
            {"id": "q2", "question": "Where are they going to have lunch?", "options": ["At Mark's place", "At a new Italian restaurant", "At his sister's apartment", "At school"], "correctAnswer": "At a new Italian restaurant", "explanation": "Eles vão almoçar no novo restaurante italiano."},
            {"id": "q3", "question": "Why can't Mark stay out all weekend?", "options": ["He has to work", "He has an English test on Sunday evening", "He is going to travel", "He doesn't like Italian food"], "correctAnswer": "He has an English test on Sunday evening", "explanation": "Ele diz: 'I have to study for my English test on Sunday evening.'"},
        ],
    },
    {
        "id": "en-b1-job-interview",
        "languageId": "en",
        "level": "B1",
        "title": "A Job Interview",
        "description": "Um trecho de entrevista de emprego em uma empresa de tecnologia.",
        "topic": "Compreensão auditiva",
        "durationSeconds": 55,
        "accent": "American English",
        "audioUrl": None,
        "transcript": (
            "Good morning, Sofia. Thank you for coming. Could you tell me a little about your experience? "
            "Of course. I have worked as a customer support analyst for three years. "
            "I enjoy helping people solve problems, and I have recently started learning data analysis. "
            "That's interesting. Why do you want to join our company? "
            "Because your team is known for its excellent customer service, and I believe I can grow here. "
            "Great. Do you have any questions for us? "
            "Yes. How do you measure success in this role?"
        ),
        "questions": [
            {"id": "q1", "question": "How long has Sofia worked as a customer support analyst?", "options": ["One year", "Two years", "Three years", "Five years"], "correctAnswer": "Three years", "explanation": "Ela diz: 'I have worked as a customer support analyst for three years.'"},
            {"id": "q2", "question": "What has Sofia recently started learning?", "options": ["Web design", "Data analysis", "Marketing", "Spanish"], "correctAnswer": "Data analysis", "explanation": "Sofia diz que começou a aprender análise de dados recentemente."},
            {"id": "q3", "question": "Why does Sofia want to join the company?", "options": ["Because the salary is higher", "Because the company is close to her house", "Because the team is known for excellent customer service", "Because she wants to change careers"], "correctAnswer": "Because the team is known for excellent customer service", "explanation": "Ela cita o excelente atendimento ao cliente pelo qual a equipe é conhecida."},
        ],
    },
    {
        "id": "en-b2-remote-work",
        "languageId": "en",
        "level": "B2",
        "title": "The Future of Remote Work",
        "description": "Um comentário sobre vantagens e desafios do trabalho remoto.",
        "topic": "Compreensão auditiva",
        "durationSeconds": 60,
        "accent": "British English",
        "audioUrl": None,
        "transcript": (
            "Remote work has fundamentally changed the way many companies operate. "
            "Employees no longer have to spend hours commuting, which gives them more flexibility and, in many cases, a better work-life balance. "
            "However, working from home can also make it harder to separate professional and personal life. "
            "Some people find it difficult to switch off at the end of the day. "
            "For this reason, several organizations have adopted a hybrid model, allowing staff to work remotely a few days a week and come to the office on others. "
            "This approach seems to combine the advantages of both worlds."
        ),
        "questions": [
            {"id": "q1", "question": "What advantage of remote work is mentioned first?", "options": ["Higher salaries", "Less commuting time", "Faster promotions", "Better technology"], "correctAnswer": "Less commuting time", "explanation": "O texto cita que os funcionários não precisam mais gastar horas no deslocamento."},
            {"id": "q2", "question": "What challenge of working from home is mentioned?", "options": ["Difficulty separating professional and personal life", "Lack of internet access", "More frequent meetings", "Fewer job opportunities"], "correctAnswer": "Difficulty separating professional and personal life", "explanation": "O áudio menciona que pode ser difícil separar a vida profissional da pessoal."},
            {"id": "q3", "question": "Why have some organizations adopted a hybrid model?", "options": ["To reduce salaries", "To avoid hiring new staff", "To combine the benefits of remote and office work", "To make commuting longer"], "correctAnswer": "To combine the benefits of remote and office work", "explanation": "O modelo híbrido combina as vantagens dos dois mundos, segundo o texto."},
        ],
    },
]

LISTENING_IDS = {item["id"] for item in LISTENING_ITEMS}
