# PoLearn

Plataforma gamificada de aprendizagem de idiomas com IA, aprendizagem adaptativa, repetição espaçada de vocabulário (SM-2), professor particular com contexto real do aluno, conversação avaliada em gramática e comunicação, leitura, escuta, escrita, conquistas, desafios semanais e ranking validado no servidor.

O projeto segue a especificação **PoLearn SPEC v1.0**, com uma decisão explícita de arquitetura: **o backend é escrito em Python (FastAPI)** em vez da recomendação original em Node/Fastify, mantendo o frontend em **React 19 + TypeScript + Vite + TanStack Router + TanStack Query + Zustand + Tailwind CSS 4 + React Hook Form + Zod**.

> **Segurança primeiro:** a chave do Gemini (`GEMINI_API_KEY`) existe **somente no backend**. Nenhuma chamada de IA é feita pelo navegador. Gabaritos, explicações, XP, streak, conquistas, desafios e ranking são calculados e validados exclusivamente no servidor.

## Sumário

- [Arquitetura](#arquitetura)
- [Funcionalidades](#funcionalidades)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Como rodar localmente](#como-rodar-localmente)
- [Variáveis de ambiente](#variáveis-de-ambiente)
- [Modos de execução](#modos-de-execução)
- [API](#api)
- [Coleções do Firestore](#coleções-do-firestore)
- [Regras de segurança](#regras-de-segurança)
- [Gamificação e aprendizagem adaptativa](#gamificação-e-aprendizagem-adaptativa)
- [Testes, lint e build](#testes-lint-e-build)
- [Seed de conteúdo](#seed-de-conteúdo)
- [Deploy em produção](#deploy-em-produção)
- [Capturas / demo](#capturas--demo)

## Arquitetura

```text
Navegador (React 19 SPA)
   │  Bearer token (Firebase Auth ou token dev local)
   ▼
Backend Python / FastAPI  ──────►  Gemini API (somente servidor, com rotação de chaves)
   │                                 ou StubProvider determinístico em dev/testes
   ▼
Cloud Firestore (produção) ou MemoryStore (dev/testes)
```

- O frontend conversa apenas com `/api/*` (proxy do Vite em desenvolvimento).
- A autenticação usa **Firebase Auth** em produção. Em desenvolvimento existe um modo local (`AUTH_MODE=dev` / `VITE_AUTH_MODE=dev`) com token `dev.<payload base64url>`, aceito apenas fora de produção.
- O backend isola o provedor de IA atrás de um protocolo (`AiProvider`), implementado por `GeminiProvider` (REST via `httpx`, com rotação entre `GEMINI_API_KEY` e `GEMINI_API_KEY_2`) e `StubProvider` (respostas determinísticas para demonstração e testes).
- O acesso a dados passa por uma abstração `Store` com duas implementações: `MemoryStore` (dev/testes) e `FirestoreStore` (produção). Consultas usam no máximo um filtro `==` no Firestore e filtram/ordenam em memória, evitando índices compostos.
- O backend expõe `/health` e `/api/health`, documentação OpenAPI em `/docs` e cabeçalhos básicos de segurança.

## Funcionalidades

- **Autenticação e onboarding:** login, cadastro, recuperação de senha, escolha de idioma, nível CEFR (A1–C2) com teste de nivelamento opcional e meta diária de XP.
- **Dashboard adaptativo:** próxima lição, recomendações geradas por regras (pontos fracos, vocabulário devido, meta diária, erros recorrentes, alternância leitura/escuta etc.), atividades recentes e atalhos.
- **Trilha de lições:** 7 idiomas, 24 lições e 88 exercícios no conteúdo base, organizados por níveis A1–C2. O jogador suporta os 7 tipos de exercício: múltipla escolha, completar lacuna, ordenar palavras, tradução, identificar erro, relacionar (matching) e arrastar/soltar (drag-and-drop).
- **Prática personalizada:** geração de exercícios com IA considerando nível, tópicos fracos e erros recorrentes, com fallback automático para o banco de exercícios quando a IA está em modo demonstração ou indisponível.
- **Vocabulário e flashcards:** catálogo, vocabulário pessoal, palavras personalizadas, favoritos, revisão com **SM-2** (`De novo`, `Difícil`, `Bom`, `Fácil`) e bônus diário de XP.
- **Professor IA:** seis modos (`Tirar dúvidas`, `Professor`, `Corretor`, `Conversação`, `Exercícios`, `Preparação`), com contexto real do aluno (idioma, nível, tópicos fracos, erros recorrentes, vocabulário aprendido e atividades recentes), histórico de conversas e cota diária de IA por usuário.
- **Conversação:** cenários por idioma e nível, respostas da IA, avaliação final separando **gramática** de **comunicação** e de construção de frases, feedback por mensagem, XP e domínio do tópico `Conversação`.
- **Leitura:** textos com glossário, perguntas de interpretação, adaptação de nível com IA e progresso por texto.
- **Escuta:** itens com transcrição, reprodução por voz do navegador (SpeechSynthesis) em velocidade lenta/normal, perguntas de compreensão e progresso.
- **Escrita:** propostas com faixa de palavras, correção detalhada com IA (notas, texto corrigido, correções explicadas e sugestões) e histórico de submissões.
- **Progresso:** visão geral, precisão, sequência, atividade semanal, domínio por tópico, erros recorrentes, sessões recentes e desafios semanais.
- **Gamificação:** XP por exercício, lição, revisão, conversa, leitura, escuta, escrita, meta diária e desafios semanais; níveis por curva de XP; 11 conquistas; ranking por período (geral/semanal/mensal) com filtros de idioma e nível.

## Estrutura do repositório

```text
.
├── backend/
│   ├── app/
│   │   ├── ai/            # provider Gemini/Stub, schemas, prompts, serviço de IA
│   │   ├── content/       # idiomas, lições, exercícios, vocabulário, conquistas, etc.
│   │   ├── core/          # erros, tempo, ids, respostas, autenticação, Firebase
│   │   ├── modules/       # features: users, learning, exercises, vocabulary, teacher,
│   │   │                  # conversation, reading, listening, writing, progress,
│   │   │                  # gamification, recommendations
│   │   ├── store/         # Store protocol + MemoryStore + FirestoreStore
│   │   ├── config.py      # Settings (pydantic-settings) e validações de produção
│   │   ├── context.py     # AppContext (settings, store, auth, ai, clock)
│   │   └── main.py        # fábrica FastAPI, middlewares, handlers, rotas
│   ├── scripts/seed.py    # CLI de seed do Firestore
│   ├── tests/             # testes de API e unitários (pytest)
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── pyproject.toml
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/    # AppShell, ExercisePlayer, XpResult, ui/*
│   │   ├── hooks/         # useMe e hooks de dados
│   │   ├── lib/           # auth, tipos, formatação
│   │   ├── routes/        # rotas file-based do TanStack Router
│   │   └── services/      # api.ts (cliente HTTP) e firebase.ts (auth)
│   ├── public/            # imagens e ícones originais
│   ├── .env.example
│   └── package.json
├── scripts/dev.sh         # sobe backend + frontend juntos
├── firestore.rules        # regras de segurança do Firestore
├── firestore.indexes.json
├── firebase.json
├── Makefile
└── README.md
```

## Como rodar localmente

Pré-requisitos: **Python 3.12+**, **Node.js 20+** e **npm**.

```bash
# 1. Backend
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env          # opcional: os padrões de dev já funcionam
.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 3333

# 2. Frontend (em outro terminal)
cd frontend
npm install
cp .env.example .env          # opcional: VITE_AUTH_MODE=dev por padrão
npm run dev
```

Ou, na raiz do projeto:

```bash
make setup      # instala dependências de backend e frontend
make dev        # sobe API (3333) + Vite (5173)
```

Abra **http://localhost:5173**. Em modo dev, cadastre-se com qualquer e-mail válido e senha com pelo menos 6 caracteres; a autenticação local simula um usuário Firebase. O backend usa `MemoryStore` e `StubProvider` por padrão, com conteúdo base carregado automaticamente no startup (`SEED_ON_START=true`).

> Sem `GEMINI_API_KEY`, a interface exibe um aviso de **modo demonstração da IA** e as respostas são simuladas de forma determinística. Todo o restante do fluxo funciona normalmente.

### Scripts úteis

| Comando | Descrição |
| --- | --- |
| `make dev` | Sobe backend e frontend em modo desenvolvimento |
| `make backend` | Apenas a API FastAPI com reload |
| `make frontend` | Apenas o Vite |
| `make test` | Testes do backend |
| `make lint` | Ruff (backend) + ESLint (frontend) |
| `make build` | Build de produção do frontend (`tsc -b && vite build`) |
| `make check` | Testes + lint + build |
| `make seed` | Carrega conteúdo base no Firestore |
| `make emulators` | Sobe emuladores Firebase Auth + Firestore (requer Firebase CLI) |

## Variáveis de ambiente

### Backend (`backend/.env`)

| Variável | Padrão (dev) | Descrição |
| --- | --- | --- |
| `APP_ENV` | `development` | `development`, `test` ou `production` |
| `PORT` / `HOST` | `3333` / `0.0.0.0` | Endereço da API |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Origens permitidas, separadas por vírgula |
| `TIMEZONE` | `America/Sao_Paulo` | Fuso usado para meta diária, streak, desafios e ranking |
| `DATA_BACKEND` | `memory` (dev) / `firestore` (prod) | Persistência |
| `AUTH_MODE` | `dev` (dev) / `firebase` (prod) | Verificação de tokens |
| `SEED_ON_START` | `true` (dev) / `false` (prod) | Carrega conteúdo base ao subir a API |
| `FIREBASE_PROJECT_ID` | — | ID do projeto Firebase |
| `FIREBASE_SERVICE_ACCOUNT_PATH` | — | Caminho do JSON da conta de serviço |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | — | JSON da conta de serviço em linha única |
| `FIRESTORE_EMULATOR_HOST` / `FIREBASE_AUTH_EMULATOR_HOST` | — | Emuladores locais |
| `GEMINI_API_KEY` / `GEMINI_API_KEY_2` | — | Chaves do Gemini (rotação automática; somente backend) |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Modelo usado |
| `AI_PROVIDER` | `gemini` se houver chave, senão `stub` | `gemini` ou `stub` (stub proibido em produção) |
| `AI_DAILY_LIMIT` | `40` | Limite diário de chamadas de IA por usuário |
| `XP_*` | valores da spec | XP de exercício, lição, revisão, meta, desafio, conversa, leitura, escuta e escrita |
| `DEFAULT_DAILY_GOAL` | `50` | Meta diária padrão para novos usuários |

Em **produção** (`APP_ENV=production`), a aplicação exige `AUTH_MODE=firebase`, `DATA_BACKEND=firestore`, `AI_PROVIDER=gemini` e `GEMINI_API_KEY` definida; qualquer tentativa de usar `dev`, `memory` ou `stub` falha na inicialização das configurações.

### Frontend (`frontend/.env`)

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `VITE_API_URL` | `/api` | Base da API (em dev o proxy do Vite envia `/api` para `localhost:3333`) |
| `VITE_API_PROXY_TARGET` | `http://localhost:3333` | Destino do proxy de desenvolvimento |
| `VITE_AUTH_MODE` | `dev` | `dev` (local) ou `firebase` (produção) |
| `VITE_FIREBASE_API_KEY` | — | Chave web pública do Firebase |
| `VITE_FIREBASE_AUTH_DOMAIN` | — | Domínio de autenticação |
| `VITE_FIREBASE_PROJECT_ID` | — | ID do projeto |
| `VITE_FIREBASE_APP_ID` | — | ID do app web |
| `VITE_FIREBASE_STORAGE_BUCKET` | — | Bucket (opcional) |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | — | Sender ID (opcional) |

> **Nunca** adicione `GEMINI_API_KEY` ao `.env` do frontend nem a variáveis `VITE_*`. Chaves `VITE_*` são embutidas no bundle do navegador.

## Modos de execução

### Desenvolvimento local (padrão)

- `DATA_BACKEND=memory`, `AUTH_MODE=dev`, `AI_PROVIDER=stub` (se não houver chave) ou `gemini` (se houver chave).
- Seed automático no startup.
- Para testar a IA real localmente, basta definir `GEMINI_API_KEY` no `backend/.env`; com chave presente o provedor Gemini é ativado automaticamente.
- Para persistir localmente no Firestore Emulator:

```bash
firebase emulators:start --only auth,firestore
FIRESTORE_EMULATOR_HOST=localhost:8080 FIREBASE_AUTH_EMULATOR_HOST=localhost:9099 \
  DATA_BACKEND=firestore AUTH_MODE=firebase APP_ENV=development \
  .venv/bin/uvicorn app.main:app --reload --port 3333
```

### Produção

- `APP_ENV=production`, `DATA_BACKEND=firestore`, `AUTH_MODE=firebase`, `AI_PROVIDER=gemini`, `SEED_ON_START=false`.
- Credenciais do Firebase Admin via `FIREBASE_SERVICE_ACCOUNT_JSON`, `FIREBASE_SERVICE_ACCOUNT_PATH` ou Application Default Credentials.
- Frontend com `VITE_AUTH_MODE=firebase`, chaves públicas do Firebase e `VITE_API_URL` apontando para a URL pública da API (ou use um proxy reverso no mesmo domínio para `/api`).
- Rode o seed uma vez contra o Firestore de produção: `make seed` (ou `cd backend && .venv/bin/python -m scripts.seed --backend firestore`).

## API

Todas as rotas (exceto health) exigem `Authorization: Bearer <token>` e retornam erros no envelope `{"error": {"code", "message", "details?}}`.

| Grupo | Principais rotas |
| --- | --- |
| Saúde | `GET /`, `GET /api/health`, `GET /health`, `GET /docs` |
| Usuários / auth | `GET /api/me`, `PATCH /api/me`, `GET /api/languages`, `POST /api/me/languages`, `POST /api/me/active-language`, `PATCH /api/me/languages/{languageId}`, `GET/POST /api/placement/{languageId}` |
| Aprendizagem | `GET /api/lessons`, `GET /api/lessons/{lessonId}`, `POST /api/lessons/{lessonId}/start`, `POST /api/sessions/{sessionId}/submit` |
| Prática | `POST /api/practice/generate` |
| Vocabulário | `GET /api/vocabulary`, `POST /api/vocabulary/items`, `PATCH/DELETE /api/vocabulary/items/{vocabularyId}`, `GET /api/vocabulary/review`, `POST /api/vocabulary/items/{vocabularyId}/review`, `POST /api/vocabulary/review/complete` |
| Dashboard e progresso | `GET /api/dashboard`, `GET /api/progress/overview`, `GET /api/progress/history`, `GET /api/progress/mastery` |
| Gamificação | `GET /api/gamification/summary`, `GET /api/gamification/achievements`, `GET /api/ranking` |
| Professor IA | `GET /api/teacher/modes`, `GET/POST /api/teacher/conversations`, `GET/DELETE /api/teacher/conversations/{id}`, `POST /api/teacher/conversations/{id}/messages` |
| Conversação | `GET /api/conversation/scenarios`, `GET/POST /api/conversation/sessions`, `GET/DELETE /api/conversation/sessions/{id}`, `POST /api/conversation/sessions/{id}/messages`, `POST /api/conversation/sessions/{id}/evaluate` |
| Leitura | `GET /api/reading`, `GET /api/reading/{id}`, `POST /api/reading/{id}/adapt`, `POST /api/reading/{id}/submit` |
| Escuta | `GET /api/listening`, `GET /api/listening/{id}`, `POST /api/listening/{id}/submit` |
| Escrita | `GET /api/writing/prompts`, `GET /api/writing/prompts/{id}`, `POST /api/writing/submit`, `GET /api/writing/submissions` |

Os endpoints de exercícios, nivelamento, leitura e escuta nunca retornam `correctAnswer`, `acceptAnswers` ou `explanation` antes da correção. A correção de respostas é feita no servidor com normalização Unicode (acentos, caixa, pontuação e espaços).

## Coleções do Firestore

Conteúdo base:

- `languages`, `lessons`, `exercises`, `vocabulary`, `achievements`
- `readingTexts`, `listeningItems`, `writingPrompts`, `conversationScenarios`

Dados por usuário e derivados:

- `users` — perfil, XP total, sequência, meta diária, idioma ativo, contadores e conquistas
- `userLanguages` — matrículas por idioma e nível atual
- `studySessions`, `sessionExercises`, `userAnswers` — sessões de estudo, snapshot privado dos exercícios e respostas
- `lessonProgress`, `userProgress` — conclusão de lições e domínio adaptativo por tópico
- `userVocabulary` — vocabulário pessoal e estado SM-2
- `userAchievements` — conquistas desbloqueadas
- `leaderboard` — entradas materializadas de ranking (geral/semanal/mensal)
- `teacherConversations`, `conversationSessions` — histórico do professor IA e diálogos
- `readingProgress`, `listeningProgress`, `writingSubmissions` — progresso e submissões
- `aiUsage` — cota diária de chamadas de IA por usuário

## Regras de segurança

O arquivo [`firestore.rules`](firestore.rules) segue o princípio de menor privilégio:

- Clientes autenticados podem **ler apenas o próprio documento** em `users` e atualizar somente `name`, `photoURL`, `dailyGoalXP` e `updatedAt`, com validação de tipos e limites. XP, streak, nível, conquistas, idiomas e demais campos privilegiados são gravados apenas pelo backend via Admin SDK.
- `leaderboard` é somente leitura para usuários autenticados; nunca aceita escrita do cliente. O ranking não expõe e-mails.
- Conteúdo pedagógico público (`languages`, `lessons`, `vocabulary`, `achievements`, `readingTexts`, `listeningItems`, `writingPrompts`, `conversationScenarios`) é legível, mas não gravável pelo cliente.
- `exercises` e todas as coleções privadas/de respostas/sessões/IA são **negadas para leitura e escrita no cliente** — somente o backend (Admin SDK) acessa.
- Qualquer coleção não listada é negada por padrão.

Valide as regras com o Firebase Emulator Suite (`make emulators`) antes de publicar com `firebase deploy --only firestore:rules,firestore:indexes`.

## Gamificação e aprendizagem adaptativa

- **XP:** exercício acerto `10`, bônus de lição concluída `30`, revisão diária de vocabulário `15`, bônus de meta diária `50`, desafio semanal `100`, conversação `40`, leitura `20`, escuta `20`, escrita `20`.
- **Níveis:** `xp_para_nivel(n) = 100 * (n - 1) * n // 2`.
- **Sequência (streak):** calculada com datas no fuso configurado; um dia sem atividade reinicia a sequência mantendo o recorde.
- **Meta diária:** o bônus é reavaliado após bônus de desafios e conquistas, então a meta pode ser atingida por recompensas.
- **Conquistas (11):** primeira lição, primeiro chat com IA, primeira conversa, 10 palavras, sequência de 3 e 7 dias, 50 flashcards, 100 exercícios, 100 palavras, semana completa e 500 XP.
- **Desafios semanais:** XP semanal (300), flashcards (20), lições (3) e conversação (1), com recompensa única por semana.
- **Domínio adaptativo:** cada tópico começa em 0,5; acerto atualiza `m = m + (1 - m) * 0,2`; erro atualiza `m = m * 0,75`. Tópicos com domínio `< 65%` e pelo menos 2 tentativas são considerados fracos; erros recorrentes exigem pelo menos 2 erros e proporção ≥ 40%.
- **Regra de lição:** uma lição com zero acertos não concede bônus de lição nem marca progresso como concluído; o contador de lições só avança na primeira conclusão distinta da lição.
- **Vocabulário SM-2:** avaliações `again`, `hard`, `good`, `easy` mapeiam para qualidade 2, 3, 4 e 5, atualizando fator de facilidade, intervalo, repetições e domínio. O bônus de XP de revisão é concedido uma vez por dia.
- **Ranking:** materializado no servidor a partir de atividades reais; usuários com 0 XP não aparecem e recebem `currentUserRank: null`.

## Testes, lint e build

```bash
# Backend
cd backend
APP_ENV=test .venv/bin/pytest -q
.venv/bin/ruff check app scripts tests

# Frontend
cd frontend
npm run lint
npm run build
```

A suíte do backend cobre saúde/autenticação, fluxo de lições e sessões, progresso/recomendações, vocabulário/SM-2, gamificação/ranking/desafios, professor IA, conversação, leitura/escuta/escrita, segurança (isolamento entre usuários, proteção de gabaritos, campos forjados, cota de IA, validação de produção) e testes unitários de normalização de respostas, schemas de IA e rotação de chaves do provedor Gemini.

## Seed de conteúdo

O conteúdo base fica em `backend/app/content/` e é carregado por `seed_all`:

- 7 idiomas (inglês, espanhol, francês, alemão, mandarim, japonês e árabe)
- 24 lições e 88 exercícios
- 63 palavras de vocabulário
- 11 conquistas
- 5 textos de leitura, 5 itens de escuta, 8 propostas de escrita e 9 cenários de conversação

Em desenvolvimento, o seed roda automaticamente no startup (`SEED_ON_START=true`). Em produção, execute o CLI uma vez com credenciais do Firebase Admin:

```bash
cd backend
.venv/bin/python -m scripts.seed --backend firestore
```

## Deploy em produção

1. **Firebase:** crie o projeto, ative Authentication (e-mail/senha), Firestore e publique as regras/índices (`firebase deploy --only firestore:rules,firestore:indexes`).
2. **Backend:** publique `backend/` em qualquer plataforma que rode Python 3.12 (Render, Cloud Run, Fly.io etc.) com as variáveis de produção. Configure `CORS_ORIGINS` com o domínio do frontend e forneça a conta de serviço do Firebase e a(s) chave(s) do Gemini apenas como secrets do servidor.
3. **Frontend:** gere o build com `VITE_API_URL` apontando para a API pública, `VITE_AUTH_MODE=firebase` e as chaves públicas `VITE_FIREBASE_*`; publique `frontend/dist` (Vercel, Netlify, Firebase Hosting etc.) com fallback de SPA para `index.html`.
4. **Seed:** rode o seed no Firestore de produção antes de abrir para os usuários.
5. **Healthcheck:** configure o monitoramento para `/api/health`.

## Capturas / demo

![Demo do PoLearn](frontend/public/registro.gif)

![Demo do PoLearn](frontend/public/poelarn-idioma.gif)
![Demo do PoLearn](frontend/public/polean-home.gif)
![Demo do PoLearn](frontend/public/polearn-drag.gif)
![Demo do PoLearn](frontend/public/polearn-drop.gif)
![Demo do PoLearn](frontend/public/polearn-question.gif)

## Links

- Projeto original: https://polearn.onrender.com/
- LinkedIn: https://www.linkedin.com/in/tiago-santos-b10165376/
