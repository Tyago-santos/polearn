from __future__ import annotations

# Conteúdo didático base (pode ser substituído/expandido no Firestore).
# Estrutura de cada lição: introdução, explicação, exemplos práticos e resumo.


def lesson(
    id_: str,
    language_id: str,
    level: str,
    order: int,
    title: str,
    topic: str,
    description: str,
    introduction: str,
    explanation: str,
    examples: list[tuple[str, str, str]],
    summary: str,
    *,
    estimated_minutes: int = 10,
) -> dict:
    return {
        "id": id_,
        "languageId": language_id,
        "level": level,
        "order": order,
        "title": title,
        "topic": topic,
        "description": description,
        "status": "published",
        "estimatedMinutes": estimated_minutes,
        "content": {
            "introduction": introduction,
            "explanation": explanation,
            "examples": [
                {"source": source, "translation": translation, "note": note}
                for source, translation, note in examples
            ],
            "summary": summary,
        },
    }


LESSONS: list[dict] = [
    # ------------------------------------------------------------------ ENGLISH A1
    lesson(
        "en-a1-introductions", "en", "A1", 1, "Apresentações pessoais", "Apresentações pessoais",
        "Aprenda a dizer seu nome, de onde você é e cumprimentar alguém em inglês.",
        "Apresentar-se é a primeira coisa que fazemos ao conhecer alguém. Em inglês, usamos frases curtas e simples: dizer o nome, a origem e responder a um cumprimento.",
        "Use **My name is...** ou **I am...** para dizer seu nome.\n\n"
        "Para dizer de onde você é, use **I am from + lugar**: I am from Brazil.\n\n"
        "Para perguntar o nome de alguém: **What is your name?** Para perguntar a origem: **Where are you from?**\n\n"
        "Ao conhecer alguém, **Nice to meet you** significa \"Prazer em conhecê-lo(a)\".",
        [
            ("My name is Ana.", "Meu nome é Ana.", "Forma mais comum de se apresentar."),
            ("I am from Brazil.", "Eu sou do Brasil.", "I am = I'm (contração)."),
            ("Where are you from?", "De onde você é?", "Pergunta usada para saber a origem."),
        ],
        "Você aprendeu a dizer seu nome, sua origem e a perguntar os dados de outra pessoa usando frases simples com o verbo to be.",
    ),
    lesson(
        "en-a1-greetings", "en", "A1", 2, "Cumprimentos", "Cumprimentos",
        "Aprenda saudações formais e informais e como se despedir em inglês.",
        "Cumprimentos abrem uma conversa. Em inglês, a saudação muda conforme a hora do dia e o grau de formalidade.",
        "**Saudações:** Hello / Hi (Olá); Good morning (bom dia); Good afternoon (boa tarde); Good evening (boa noite, ao chegar).\n\n"
        "**Pergunta comum:** How are you? (Como você está?) — respostas: I'm fine, thank you. / I'm good, thanks.\n\n"
        "**Despedidas:** Goodbye / Bye (tchau); See you later (até mais); Good night (boa noite, ao sair/ir dormir).\n\n"
        "Atenção: **Good evening** é usada ao chegar à noite; **Good night** é usada ao se despedir ou ir dormir.",
        [
            ("Good morning! How are you?", "Bom dia! Como você está?", "Good morning é usado até o meio-dia."),
            ("I'm fine, thank you.", "Estou bem, obrigado(a).", "Resposta educada e comum."),
            ("See you later!", "Até mais!", "Despedida informal."),
        ],
        "Você aprendeu a cumprimentar conforme a hora do dia, perguntar como alguém está e se despedir de forma adequada.",
    ),
    lesson(
        "en-a1-numbers", "en", "A1", 3, "Números", "Números",
        "Aprenda os números de 0 a 100 e como usá-los para idade, telefone e preços.",
        "Os números aparecem em idades, horários, preços e telefones. Comece decorando de 0 a 20 e depois siga as dezenas.",
        "**0–10:** zero, one, two, three, four, five, six, seven, eight, nine, ten.\n\n"
        "**11–20:** eleven, twelve, thirteen, fourteen, fifteen, sixteen, seventeen, eighteen, nineteen, twenty.\n\n"
        "**Dezenas:** thirty (30), forty (40), fifty (50), sixty (60), seventy (70), eighty (80), ninety (90), one hundred (100). Para formar 21, 32 etc., use hífen: twenty-one, thirty-two.\n\n"
        "Para perguntar a idade: **How old are you?** — I am twenty years old.",
        [
            ("I have two brothers.", "Eu tenho dois irmãos.", "Número + substantivo no plural."),
            ("My phone number is five-five-five, one-two-three-four.", "Meu telefone é 555-1234.", "Dizemos os dígitos separadamente."),
            ("It costs twenty-five dollars.", "Custa vinte e cinco dólares.", "Números compostos usam hífen."),
        ],
        "Você reconhece os números de 0 a 100 e consegue usá-los para falar de idade, telefone e preços.",
    ),
    lesson(
        "en-a1-colors", "en", "A1", 4, "Cores", "Cores",
        "Aprenda as cores principais e como descrever objetos com adjetivos de cor.",
        "As cores são adjetivos. Em inglês, o adjetivo vem **antes** do substantivo: a blue car (um carro azul).",
        "**Cores básicas:** red (vermelho), blue (azul), green (verde), yellow (amarelo), black (preto), white (branco), orange (laranja), purple (roxo), pink (rosa), brown (marrom), grey/gray (cinza).\n\n"
        "Para perguntar a cor: **What color is it?** — It is blue. / It's blue.\n\n"
        "Diferente do português, a cor não muda de gênero nem de número: two red cars (dois carros vermelhos).",
        [
            ("The sky is blue.", "O céu é azul.", "Cor usada após o verbo to be."),
            ("She has a red dress.", "Ela tem um vestido vermelho.", "A cor vem antes do substantivo."),
            ("What color is your car?", "Qual é a cor do seu carro?", "Pergunta sobre cor."),
        ],
        "Você aprendeu as cores mais comuns e a posição correta do adjetivo de cor em inglês.",
    ),
    lesson(
        "en-a1-family", "en", "A1", 5, "Família", "Família",
        "Amplie o vocabulário da família e aprenda a usar have/has e o possessivo 's.",
        "Falar da família exige vocabulário de parentesco e, muitas vezes, o verbo have/has e o caso possessivo.",
        "**Vocabulário:** mother/mom (mãe), father/dad (pai), parents (pais), brother (irmão), sister (irmã), son (filho), daughter (filha), grandmother (avó), grandfather (avô), aunt (tia), uncle (tio), cousin (primo/a).\n\n"
        "**Have/has:** I/you/we/they have; he/she/it has. Ex.: I have one sister. She has two brothers.\n\n"
        "**Possessivo 's:** Maria's brother = o irmão da Maria. The 's vem depois do dono.",
        [
            ("I have two sisters.", "Eu tenho duas irmãs.", "Com I usamos have."),
            ("She has one brother.", "Ela tem um irmão.", "Com she usamos has."),
            ("This is my mother's car.", "Este é o carro da minha mãe.", "O apóstrofo + s indica posse."),
        ],
        "Você aprendeu o vocabulário de família, a diferença entre have e has e como usar o possessivo 's.",
    ),
    lesson(
        "en-a1-verb-to-be", "en", "A1", 6, "Verb to be", "Verb to be",
        "Domine o verbo to be (am, is, are) nas formas afirmativa, negativa e interrogativa.",
        "O verbo to be significa \"ser\" ou \"estar\" e é um dos mais usados em inglês. Ele muda conforme o pronome e aparece em apresentações, descrições e localizações.",
        "**Afirmativa:** I am (I'm); You/We/They are (you're, we're, they're); He/She/It is (he's, she's, it's).\n\n"
        "**Negativa:** I am not (I'm not); You/We/They are not (aren't); He/She/It is not (isn't).\n\n"
        "**Interrogativa:** invertemos o verbo e o sujeito: Are you a student? Is she your friend? Para respostas curtas: Yes, I am. / No, I'm not.",
        [
            ("I am a student.", "Eu sou um estudante.", "Use am com I."),
            ("They aren't at home.", "Eles não estão em casa.", "Aren't = are not."),
            ("Is she your teacher?", "Ela é sua professora?", "Na pergunta, o verbo vem antes do sujeito."),
        ],
        "Você sabe usar am, is e are para afirmar, negar e perguntar sobre identidade, características e lugares.",
    ),
    lesson(
        "en-a1-pronouns", "en", "A1", 7, "Pronomes pessoais", "Pronomes pessoais",
        "Aprenda os pronomes sujeito e objetos e quando usar cada um em inglês.",
        "Os pronomes substituem nomes e evitam repetição. Em inglês, o pronome sujeito sempre aparece antes do verbo.",
        "**Pronomes sujeito:** I (eu), you (você/vocês), he (ele), she (ela), it (ele/ela para coisas e animais), we (nós), they (eles/elas).\n\n"
        "**Pronomes objeto:** me, you, him, her, it, us, them — aparecem depois do verbo ou de preposição: I love her. / This is for them.\n\n"
        "Atenção: **it** é usado para coisas e animais, e **they** também pode significar \"elas\" e \"eles\". Em inglês, o pronome sujeito nunca pode ser omitido: *Is raining* (errado) → **It is raining**.",
        [
            ("She is my friend.", "Ela é minha amiga.", "Sujeito da frase."),
            ("We work together.", "Nós trabalhamos juntos.", "We = nós."),
            ("I see them every day.", "Eu os vejo todos os dias.", "Them é o pronome objeto de they."),
        ],
        "Você conhece os pronomes sujeito e objeto e sabe que o pronome sujeito é obrigatório em inglês.",
    ),
    lesson(
        "en-a1-simple-present", "en", "A1", 8, "Simple Present", "Simple Present",
        "Aprenda a falar de rotinas e fatos usando o Simple Present, com do/does.",
        "O Simple Present é usado para rotinas, hábitos, gostos e fatos gerais. O ponto principal é a concordância com he, she e it.",
        "**Afirmativa:** I/You/We/They + verbo base; He/She/It + verbo + **-s/-es/-ies**: I work, she works, he goes, she studies.\n\n"
        "**Negativa:** I/You/We/They + **don't** + verbo base; He/She/It + **doesn't** + verbo base. Ex.: She doesn't like tea. (o verbo não recebe -s depois de doesn't)\n\n"
        "**Pergunta:** **Do/Does** + sujeito + verbo base? Ex.: Does she like pizza? Yes, she does. / No, she doesn't.\n\n"
        "Palavras frequentes: always, usually, often, sometimes, never, every day, on Sundays.",
        [
            ("I usually study in the morning.", "Eu geralmente estudo de manhã.", "Rotina com advérbio de frequência."),
            ("He goes to school every day.", "Ele vai à escola todos os dias.", "He + verbo com -es (go → goes)."),
            ("Does she like coffee?", "Ela gosta de café?", "Com does, o verbo fica na forma base: like."),
        ],
        "Você aprendeu a formar frases no Simple Present, incluindo a terceira pessoa com -s e o uso de do/does em perguntas e negativas.",
    ),
    # ------------------------------------------------------------------ ENGLISH A2
    lesson(
        "en-a2-simple-past", "en", "A2", 1, "Simple Past", "Simple Past",
        "Aprenda a contar ações concluídas no passado com verbos regulares e irregulares.",
        "O Simple Past descreve ações que começaram e terminaram no passado. É essencial para contar histórias, falar de ontem, da semana passada e de experiências passadas.",
        "**Verbos regulares:** recebem **-ed**: work → worked, play → played, study → studied (consoante + y → ied).\n\n"
        "**Irregulares:** têm forma própria: go → went, see → saw, have → had, do → did, eat → ate, buy → bought.\n\n"
        "**Negativa e pergunta:** usamos o auxiliar **did**. Na negativa: didn't + verbo base (I didn't go). Na pergunta: Did + sujeito + verbo base? (Did you go?).\n\n"
        "**Atenção:** o verbo principal NÃO fica no passado depois de did/didn't: *Did you went?* (errado) → **Did you go?**\n\n"
        "Expressões: yesterday, last night/week, two days ago, in 2020.",
        [
            ("I visited my grandmother yesterday.", "Eu visitei minha avó ontem.", "Verbo regular com -ed."),
            ("She went to the cinema last night.", "Ela foi ao cinema ontem à noite.", "Go é irregular: went."),
            ("Did you study for the test?", "Você estudou para a prova?", "Na pergunta usamos did + verbo base."),
            ("They didn't play soccer on Sunday.", "Eles não jogaram futebol no domingo.", "Depois de didn't, verbo base."),
        ],
        "Você aprendeu o Simple Past regular e irregular e o uso de did/didn't em perguntas e negativas. Lembre-se: depois do auxiliar did, o verbo fica na forma base.",
        estimated_minutes=12,
    ),
    lesson(
        "en-a2-present-continuous", "en", "A2", 2, "Present Continuous", "Present Continuous",
        "Descreva ações que estão acontecendo agora com am/is/are + verbo -ing.",
        "O Present Continuous é usado para ações em progresso neste momento, situações temporárias e planos já marcados para o futuro próximo.",
        "**Fórmula:** sujeito + verbo to be (am/is/are) + verbo com **-ing**.\n\n"
        "- I am studying. (I'm studying)\n- She is working. (She's working)\n- They are playing. (They're playing)\n\n"
        "**Ortografia do -ing:** play → playing; make → making (retira o e); run → running (dobra a consoante final em verbos CVC); study → studying.\n\n"
        "**Negativa:** am not / isn't / aren't + -ing. **Pergunta:** Are you studying? What are you doing?\n\n"
        "Compare: I study every day (rotina, Simple Present) x I am studying now (agora, Present Continuous).",
        [
            ("I am watching TV right now.", "Estou assistindo TV agora.", "Ação acontecendo neste momento."),
            ("She is talking on the phone.", "Ela está falando ao telefone.", "Is + verbo -ing."),
            ("What are you doing?", "O que você está fazendo?", "Pergunta no Present Continuous."),
        ],
        "Você sabe descrever ações em andamento com am/is/are + -ing e diferenciá-las das rotinas do Simple Present.",
        estimated_minutes=10,
    ),
    lesson(
        "en-a2-comparatives", "en", "A2", 3, "Comparativos e superlativos", "Comparativos e superlativos",
        "Compare pessoas e coisas usando -er, more e -est.",
        "Usamos comparativos para comparar duas coisas e superlativos para destacar uma entre várias.",
        "**Comparativo:** adjetivos curtos recebem **-er + than**: tall → taller than; big → bigger than; nice → nicer than. Adjetivos longos usam **more + adjetivo + than**: more expensive than.\n\n"
        "**Superlativo:** curtos recebem **the + -est**: the tallest; longos usam **the most + adjetivo**: the most expensive.\n\n"
        "**Irregulares:** good → better → the best; bad → worse → the worst; far → farther/further → the farthest/furthest.\n\n"
        "Para iguais usamos **as + adjetivo + as**: She is as tall as her brother.",
        [
            ("My car is faster than yours.", "Meu carro é mais rápido que o seu.", "Fast → faster than."),
            ("This is the most interesting book in the class.", "Este é o livro mais interessante da turma.", "Adjetivo longo usa the most."),
            ("Her English is better than mine.", "O inglês dela é melhor que o meu.", "Good → better (irregular)."),
        ],
        "Você aprendeu a formar comparativos e superlativos com adjetivos curtos, longos e irregulares.",
    ),
    # ------------------------------------------------------------------ ENGLISH B1
    lesson(
        "en-b1-present-perfect", "en", "B1", 1, "Present Perfect", "Present Perfect",
        "Conecte passado e presente com have/has + particípio e entenda since, for e just.",
        "O Present Perfect conecta uma ação passada a um resultado ou período que chega até o presente. Usamos com experiências de vida, ações recentes e situações que continuam.",
        "**Fórmula:** sujeito + **have/has** + past participle. I/You/We/They have (haven't); He/She/It has (hasn't).\n\n"
        "**Participio:** regular = -ed (worked, played); irregulares: go → gone, see → seen, do → done, write → written, be → been.\n\n"
        "**Usos:**\n- Experiências: I have visited Paris.\n- Ação recente com resultado agora: She has just finished her homework.\n- Situação que continua: We have lived here for five years. / since 2020.\n\n"
        "**Marcadores:** ever, never, just, already, yet, for (duração), since (ponto de início).\n\n"
        "**Diferença do Simple Past:** I have been to London (experiência, não importa quando) x I went to London in 2022 (tempo específico no passado).",
        [
            ("I have never been to Japan.", "Eu nunca fui ao Japão.", "Experiência de vida com never."),
            ("She has lived here since 2021.", "Ela mora aqui desde 2021.", "Situação que começou no passado e continua."),
            ("We have already finished the exercise.", "Nós já terminamos o exercício.", "Already indica que algo aconteceu antes do esperado."),
        ],
        "Você entende a estrutura have/has + particípio e quando usar o Present Perfect em vez do Simple Past.",
        estimated_minutes=12,
    ),
    lesson(
        "en-b1-first-conditional", "en", "B1", 2, "First Conditional", "First Conditional",
        "Fale de possibilidades reais no futuro com if + present simple e will.",
        "O First Conditional expressa situações reais ou prováveis no futuro e suas consequências.",
        "**Fórmula:** **If + sujeito + verbo no presente simples, sujeito + will + verbo base.**\n\n"
        "Ex.: If it rains, I will stay at home. (Se chover, eu ficarei em casa.)\n\n"
        "A parte com **if** pode vir primeiro ou depois; se vier primeiro, usamos vírgula. Se vier depois, não usamos vírgula: I will stay at home if it rains.\n\n"
        "**Atenção:** não usamos will depois de if: *If it will rain* (errado) → **If it rains**.\n\n"
        "Podemos usar **unless** (a menos que) = if... not: Unless you hurry, you will be late.",
        [
            ("If you study, you will pass the exam.", "Se você estudar, você vai passar na prova.", "Presente depois de if; will na consequência."),
            ("I will call you if I need help.", "Eu te ligo se precisar de ajuda.", "A ordem das orações pode ser invertida."),
            ("If she doesn't hurry, she will miss the bus.", "Se ela não se apressar, vai perder o ônibus.", "Negativa no presente depois de if."),
        ],
        "Você consegue formar frases sobre possibilidades futuras reais com if + presente e will + verbo base.",
    ),
    # ------------------------------------------------------------------ ENGLISH B2
    lesson(
        "en-b2-second-conditional", "en", "B2", 1, "Second Conditional", "Second Conditional",
        "Fale de situações hipotéticas ou improváveis com if + past simple e would.",
        "O Second Conditional é usado para hipóteses no presente ou futuro que são improváveis ou imaginárias, e para dar conselhos com If I were you.",
        "**Fórmula:** **If + sujeito + past simple, sujeito + would + verbo base.**\n\n"
        "Ex.: If I had more money, I would travel the world. (Se eu tivesse mais dinheiro, viajaria pelo mundo.)\n\n"
        "Com o verbo to be, a forma **were** é usada para todas as pessoas na linguagem formal: If I were you, I would accept the job. (Se eu fosse você...)\n\n"
        "A diferença em relação ao First Conditional é o grau de realidade: First = provável; Second = hipotético/improvável.\n\n"
        "Na consequência, podemos usar **could/might** em vez de would: If I knew her number, I could call her.",
        [
            ("If I were rich, I would buy a house by the sea.", "Se eu fosse rico, compraria uma casa à beira-mar.", "Hipótese irreal no presente."),
            ("If I were you, I would study more.", "Se eu fosse você, estudaria mais.", "Estrutura comum para dar conselhos."),
            ("What would you do if you saw a ghost?", "O que você faria se visse um fantasma?", "Pergunta com would."),
        ],
        "Você domina o Second Conditional para expressar hipóteses improváveis, dar conselhos e fazer perguntas imaginárias.",
        estimated_minutes=12,
    ),
    lesson(
        "en-b2-passive-voice", "en", "B2", 2, "Passive Voice", "Passive Voice",
        "Desloque o foco para a ação usando be + past participle.",
        "Na voz passiva, o foco está na ação ou no objeto, e não em quem a pratica. É muito usada em textos acadêmicos, notícias e instruções.",
        "**Fórmula geral:** objeto + **be (no tempo verbal adequado) + past participle** (+ by + agente, opcional).\n\n"
        "- Present Simple: English is spoken in many countries.\n- Simple Past: The bridge was built in 1990.\n- Present Perfect: The report has been finished.\n- Future: The project will be completed next month.\n\n"
        "Só verbos transitivos (que têm objeto) podem ir para a passiva.\n\n"
        "Só usamos **by + agente** quando ele é importante: The book was written by Machado de Assis.",
        [
            ("The letter was sent yesterday.", "A carta foi enviada ontem.", "Passiva no Simple Past: was + sent."),
            ("English is spoken all over the world.", "Inglês é falado no mundo todo.", "Passiva no presente: is + spoken."),
            ("The house is being painted.", "A casa está sendo pintada.", "Passiva no present continuous: is being + painted."),
        ],
        "Você entende como formar a voz passiva em diferentes tempos verbais e quando usá-la.",
    ),
    # ------------------------------------------------------------------ SPANISH
    lesson(
        "es-a1-greetings", "es", "A1", 1, "Saludos y presentaciones", "Cumprimentos",
        "Aprenda a cumprimentar e se apresentar em espanhol.",
        "Em espanhol, cumprimentamos com ¡Hola! ou conforme a hora do dia, e nos apresentamos com Me llamo... ou Soy...",
        "**Saudações:** ¡Hola! (Olá); ¡Buenos días! (Bom dia); ¡Buenas tardes! (Boa tarde); ¡Buenas noches! (Boa noite).\n\n"
        "**Apresentação:** Me llamo Ana. / Soy Ana. (Meu nome é Ana / Sou Ana). ¿Cómo te llamas? (Como você se chama?).\n\n"
        "**Origem:** Soy de Brasil. (Sou do Brasil). ¿De dónde eres? (De onde você é?).",
        [
            ("¡Hola! Me llamo Carlos.", "Olá! Meu nome é Carlos.", "Me llamo = meu nome é."),
            ("¿Cómo estás?", "Como você está?", "Pergunta informal."),
            ("Mucho gusto.", "Muito prazer.", "Usado ao conhecer alguém."),
        ],
        "Você consegue cumprimentar e se apresentar em espanhol com frases básicas.",
    ),
    lesson(
        "es-a1-verbs", "es", "A1", 2, "El verbo ser y estar", "Verbos ser e estar",
        "Diferencie os verbos ser e estar e use o presente do indicativo.",
        "Em espanhol, ser é usado para identidade, origem e características duradouras; estar para estados e localização.",
        "**Ser:** yo soy, tú eres, él/ella/usted es, nosotros somos, vosotros sois, ellos/ellas/ustedes son.\n\n"
        "**Estar:** yo estoy, tú estás, él/ella/usted está, nosotros estamos, vosotros estáis, ellos/ellas/ustedes están.\n\n"
        "Ex.: Soy estudiante. (Sou estudante) / Estoy cansado. (Estou cansado).",
        [
            ("Yo soy de Brasil.", "Eu sou do Brasil.", "Origem usa ser."),
            ("Ella está en casa.", "Ela está em casa.", "Localização usa estar."),
            ("Nosotros somos amigos.", "Nós somos amigos.", "Relação usa ser."),
        ],
        "Você diferencia ser e estar e conjuga os dois verbos no presente.",
    ),
    # ------------------------------------------------------------------ FRENCH
    lesson(
        "fr-a1-greetings", "fr", "A1", 1, "Saluer et se présenter", "Cumprimentos",
        "Aprenda a cumprimentar e se apresentar em francês.",
        "Em francês, as saudações variam conforme a hora e a formalidade. Para se apresentar, use Je m'appelle... ou Je suis...",
        "**Saudações:** Bonjour (Olá/Bom dia); Bonsoir (Boa noite, ao chegar); Salut (Oi, informal); Au revoir (Tchau).\n\n"
        "**Apresentação:** Je m'appelle Ana. (Meu nome é Ana). Comment tu t'appelles ? (Como você se chama?).\n\n"
        "**Origem:** Je suis brésilien/brésilienne. / Je viens du Brésil. Enchanté(e) !",
        [
            ("Bonjour ! Je m'appelle Paul.", "Olá! Meu nome é Paul.", "Je m'appelle = eu me chamo."),
            ("Comment ça va ?", "Como vai?", "Pergunta informal."),
            ("Je suis du Brésil.", "Eu sou do Brasil.", "Origem com de + artigo contraído."),
        ],
        "Você consegue cumprimentar e se apresentar em francês de forma simples.",
    ),
    lesson(
        "fr-a1-articles", "fr", "A1", 2, "Les articles définis", "Artigos definidos",
        "Aprenda os artigos definidos le, la, les e o gênero dos substantivos.",
        "Em francês, todo substantivo tem gênero (masculino ou feminino). O artigo definido concorda em gênero e número.",
        "**Artigos definidos:** le (masculino singular), la (feminino singular), l' (antes de vogal/h), les (plural).\n\n"
        "Ex.: le livre (o livro), la maison (a casa), l'école (a escola), les enfants (as crianças).\n\n"
        "Dica: aprenda o substantivo sempre com o seu artigo.",
        [
            ("Le livre est sur la table.", "O livro está sobre a mesa.", "le = masculino; la = feminino."),
            ("Les enfants jouent dans le parc.", "As crianças brincam no parque.", "les = plural."),
            ("L'école est grande.", "A escola é grande.", "l' antes de vogal."),
        ],
        "Você reconhece os artigos definidos e entende que os substantivos franceses têm gênero.",
    ),
    # ------------------------------------------------------------------ GERMAN
    lesson(
        "de-a1-greetings", "de", "A1", 1, "Begrüßung und Vorstellung", "Cumprimentos",
        "Aprenda a cumprimentar e se apresentar em alemão.",
        "Em alemão, as saudações mais usadas são Hallo (informal) e Guten Tag (formal). Para se apresentar, use Ich heiße... ou Ich bin...",
        "**Saudações:** Hallo! (Olá); Guten Morgen (Bom dia); Guten Tag (Bom dia/Boa tarde); Guten Abend (Boa noite); Tschüss (Tchau).\n\n"
        "**Apresentação:** Ich heiße Ana. / Ich bin Ana. Wie heißt du? (Como você se chama?).\n\n"
        "**Origem:** Ich komme aus Brasilien. (Eu venho do Brasil).",
        [
            ("Hallo! Ich heiße Max.", "Olá! Meu nome é Max.", "Ich heiße = eu me chamo."),
            ("Wie geht es dir?", "Como você está?", "Pergunta informal."),
            ("Ich komme aus Brasilien.", "Eu venho do Brasil.", "Origem com aus."),
        ],
        "Você consegue cumprimentar e se apresentar em alemão com frases simples.",
    ),
    lesson(
        "de-a1-verbs", "de", "A1", 2, "Das Verb 'sein'", "Verbo sein",
        "Conjugue o verbo sein (ser/estar) no presente.",
        "O verbo sein é irregular e muito usado para apresentações, origem e estados.",
        "**Conjugação:** ich bin, du bist, er/sie/es ist, wir sind, ihr seid, sie/Sie sind.\n\n"
        "Ex.: Ich bin Student. (Sou estudante). Sie ist müde. (Ela está cansada). Wir sind aus Brasilien. (Somos do Brasil).",
        [
            ("Ich bin Ana.", "Eu sou Ana.", "ich bin = eu sou."),
            ("Er ist mein Freund.", "Ele é meu amigo.", "er ist = ele é."),
            ("Wir sind müde.", "Nós estamos cansados.", "wir sind = nós somos/estamos."),
        ],
        "Você conjuga o verbo sein e o usa para se apresentar e descrever estados.",
    ),
    # ------------------------------------------------------------------ MANDARIN
    lesson(
        "zh-a1-greetings", "zh", "A1", 1, "问候与自我介绍", "Cumprimentos",
        "Aprenda saudações básicas e a se apresentar em mandarim.",
        "Em mandarim, a saudação mais comum é 你好 (nǐ hǎo). Para dizer seu nome, use 我叫... (wǒ jiào...).",
        "**Saudações:** 你好 (nǐ hǎo — olá); 早上好 (zǎo shang hǎo — bom dia); 谢谢 (xiè xie — obrigado); 再见 (zài jiàn — tchau).\n\n"
        "**Apresentação:** 我叫 Ana (wǒ jiào Ana — meu nome é Ana). 你是哪国人？(nǐ shì nǎ guó rén? — de que país você é?) 我是巴西人 (wǒ shì Bāxī rén — sou brasileiro).",
        [
            ("你好！我叫 Ana。", "Olá! Meu nome é Ana.", "我叫 = eu me chamo."),
            ("你叫什么名字？", "Qual é o seu nome?", "Pergunta usada para saber o nome."),
            ("我是巴西人。", "Sou brasileiro(a).", "是 indica identidade/nacionalidade."),
        ],
        "Você conhece as saudações básicas e consegue dizer seu nome em mandarim.",
    ),
    # ------------------------------------------------------------------ JAPANESE
    lesson(
        "ja-a1-greetings", "ja", "A1", 1, "あいさつと自己紹介", "Cumprimentos",
        "Aprenda saudações e a se apresentar em japonês.",
        "Em japonês, a saudação muda conforme o momento do dia. Para se apresentar, a frase típica é わたしは Ana です (Watashi wa Ana desu).",
        "**Saudações:** こんにちは (konnichiwa — olá/boa tarde); おはようございます (ohayō gozaimasu — bom dia); こんばんは (konbanwa — boa noite); ありがとうございます (arigatō gozaimasu — obrigado).\n\n"
        "**Apresentação:** はじめまして (hajimemashite — prazer); わたしは Ana です (watashi wa Ana desu — eu sou Ana); よろしくおねがいします (yoroshiku onegaishimasu — prazer em conhecê-lo).",
        [
            ("こんにちは、わたしは Ana です。", "Olá, eu sou Ana.", "は marca o tema da frase."),
            ("おげんきですか。", "Como você está?", "Pergunta educada sobre como a pessoa está."),
            ("ありがとうございます。", "Muito obrigado(a).", "Forma educada de agradecer."),
        ],
        "Você consegue cumprimentar e se apresentar em japonês com frases básicas.",
    ),
    # ------------------------------------------------------------------ ARABIC
    lesson(
        "ar-a1-greetings", "ar", "A1", 1, "التحيات والتعريف بالنفس", "Cumprimentos",
        "Aprenda cumprimentos básicos e a se apresentar em árabe.",
        "Em árabe, a saudação mais comum é السلام عليكم (as-salāmu ʿalaykum). Para dizer seu nome, use اسمي... (ismī...).",
        "**Saudações:** مرحبا (marhaban — olá); السلام عليكم (as-salāmu ʿalaykum — a paz esteja com você); صباح الخير (ṣabāḥ al-khayr — bom dia); مع السلامة (maʿa as-salāma — tchau).\n\n"
        "**Apresentação:** اسمي Ana (ismī Ana — meu nome é Ana); أنا من البرازيل (anā min al-Barāzīl — eu sou do Brasil); تشرفنا (tasharrafnā — prazer em conhecê-lo).",
        [
            ("مرحبا! اسمي Ana.", "Olá! Meu nome é Ana.", "اسمي = meu nome."),
            ("كيف حالك؟", "Como você está?", "Pergunta comum de cumprimento."),
            ("أنا من البرازيل.", "Eu sou do Brasil.", "أنا من = eu sou de."),
        ],
        "Você conhece saudações básicas e consegue se apresentar em árabe.",
    ),
]

LESSON_IDS = {item["id"] for item in LESSONS}
