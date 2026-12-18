.PHONY: setup backend frontend test lint build check seed emulators

setup:
	cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
	cd frontend && npm install

backend:
	cd backend && .venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 3333

frontend:
	cd frontend && npm run dev

test:
	cd backend && APP_ENV=test .venv/bin/pytest -q

lint:
	cd backend && .venv/bin/ruff check app scripts tests
	cd frontend && npm run lint

build:
	cd frontend && npm run build

check: test lint build

seed:
	cd backend && .venv/bin/python -m scripts.seed --backend firestore

emulators:
	firebase emulators:start --only auth,firestore

dev:
	./scripts/dev.sh
