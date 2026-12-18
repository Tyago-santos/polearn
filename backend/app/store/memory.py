from __future__ import annotations

import copy
from typing import Any, Literal

from app.store.base import Document, WhereClause, matches, sort_and_limit


class MemoryStore:
    """Store em memória com a mesma semântica do FirestoreStore (usado em dev e testes)."""

    def __init__(self) -> None:
        self._collections: dict[str, dict[str, dict[str, Any]]] = {}

    async def get(self, collection: str, doc_id: str) -> Document | None:
        data = self._collections.get(collection, {}).get(doc_id)
        if data is None:
            return None
        return {**copy.deepcopy(data), "id": doc_id}

    async def set(self, collection: str, doc_id: str, data: dict[str, Any]) -> None:
        stored = copy.deepcopy(data)
        stored.pop("id", None)
        self._collections.setdefault(collection, {})[doc_id] = stored

    async def update(self, collection: str, doc_id: str, data: dict[str, Any]) -> None:
        bucket = self._collections.setdefault(collection, {})
        if doc_id not in bucket:
            raise KeyError(f"{collection}/{doc_id} não existe")
        payload = copy.deepcopy(data)
        payload.pop("id", None)
        bucket[doc_id].update(payload)

    async def delete(self, collection: str, doc_id: str) -> None:
        self._collections.get(collection, {}).pop(doc_id, None)

    async def query(
        self,
        collection: str,
        *,
        where: list[WhereClause] | None = None,
        order_by: tuple[str, Literal["asc", "desc"]] | None = None,
        limit: int | None = None,
    ) -> list[Document]:
        docs: list[Document] = []
        for doc_id, data in self._collections.get(collection, {}).items():
            candidate = {**copy.deepcopy(data), "id": doc_id}
            if where and not all(matches(candidate, clause) for clause in where):
                continue
            docs.append(candidate)
        return sort_and_limit(docs, order_by, limit)

    # Utilidades para testes
    def clear(self) -> None:
        self._collections.clear()
