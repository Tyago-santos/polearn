"""Carrega o conteúdo base (idiomas, lições, exercícios etc.) no backend configurado.

Uso:
    python -m scripts.seed            # usa DATA_BACKEND do ambiente/.env
    python -m scripts.seed --memory   # apenas em memória (apenas demonstração)
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings  # noqa: E402
from app.content.seed import seed_all  # noqa: E402
from app.store.firestore import FirestoreStore  # noqa: E402
from app.store.memory import MemoryStore  # noqa: E402


async def main(force_memory: bool, backend: str | None) -> None:
    settings = Settings()
    if force_memory:
        store = MemoryStore()
    elif backend:
        settings.data_backend = backend  # type: ignore[assignment]
        settings.model_fields_set.add("data_backend")
        store = FirestoreStore(settings) if backend == "firestore" else MemoryStore()
    else:
        if settings.data_backend == "memory":
            print(
                "DATA_BACKEND=memory: nada a persistir. Use DATA_BACKEND=firestore ou --backend firestore.",
                file=sys.stderr,
            )
            store = MemoryStore()
        else:
            store = FirestoreStore(settings)
    counts = await seed_all(store)
    print(json.dumps({"seeded": counts}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed do conteúdo base do PoLearn")
    parser.add_argument("--memory", action="store_true", help="carrega apenas em memória")
    parser.add_argument("--backend", choices=["firestore", "memory"], default=None)
    args = parser.parse_args()
    asyncio.run(main(args.memory, args.backend))
