from __future__ import annotations

import asyncio
from typing import Any, Literal

from app.config import Settings
from app.core.firebase import ensure_firebase_app
from app.store.base import Document, WhereClause, matches, sort_and_limit


class FirestoreStore:
    """Implementação do Store sobre o Cloud Firestore.

    Consultas usam no máximo um filtro de igualdade no servidor Firestore e aplicam
    os demais filtros/ordenação em memória, evitando a necessidade de índices compostos.
    As coleções são naturalmente limitadas por usuário/idioma neste domínio.
    """

    def __init__(self, settings: Settings) -> None:
        ensure_firebase_app(settings)
        from firebase_admin import firestore

        self._client = firestore.client()

    async def get(self, collection: str, doc_id: str) -> Document | None:
        snapshot = await asyncio.to_thread(self._client.collection(collection).document(doc_id).get)
        if not snapshot.exists:
            return None
        data = snapshot.to_dict() or {}
        data["id"] = snapshot.id
        return data

    async def set(self, collection: str, doc_id: str, data: dict[str, Any]) -> None:
        payload = {k: v for k, v in data.items() if k != "id"}
        ref = self._client.collection(collection).document(doc_id)
        await asyncio.to_thread(ref.set, payload)

    async def update(self, collection: str, doc_id: str, data: dict[str, Any]) -> None:
        payload = {k: v for k, v in data.items() if k != "id"}
        ref = self._client.collection(collection).document(doc_id)
        await asyncio.to_thread(ref.set, payload, merge=True)

    async def delete(self, collection: str, doc_id: str) -> None:
        ref = self._client.collection(collection).document(doc_id)
        await asyncio.to_thread(ref.delete)

    async def query(
        self,
        collection: str,
        *,
        where: list[WhereClause] | None = None,
        order_by: tuple[str, Literal["asc", "desc"]] | None = None,
        limit: int | None = None,
    ) -> list[Document]:
        clauses = list(where or [])
        wire: WhereClause | None = None
        for clause in clauses:
            if clause[1] == "==":
                wire = clause
                break

        ref = self._client.collection(collection)
        query_ref = ref.where(wire[0], "==", wire[2]) if wire else ref

        def _fetch() -> list[Any]:
            return list(query_ref.stream())

        snapshots = await asyncio.to_thread(_fetch)
        docs: list[Document] = []
        for snapshot in snapshots:
            data = snapshot.to_dict() or {}
            data["id"] = snapshot.id
            if all(matches(data, clause) for clause in clauses):
                docs.append(data)
        return sort_and_limit(docs, order_by, limit)
