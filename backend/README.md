# PoLearn API (Python/FastAPI)

API do PoLearn. Consulte o [README principal](../README.md) para arquitetura, configuração, segurança e deploy.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env
.venv/bin/uvicorn app.main:app --reload --port 3333
APP_ENV=test .venv/bin/pytest -q
.venv/bin/ruff check app scripts tests
```
