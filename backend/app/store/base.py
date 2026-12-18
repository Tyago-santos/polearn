from __future__ import annotations

from typing import Any, Literal, Protocol

WhereOp = Literal["==", "!=", "<", "<=", ">", ">=", "in", "array_contains"]
WhereClause = tuple[str, WhereOp, Any]
Document = dict[str, Any]


def _get_path(data: dict[str, Any], field: str) -> Any:
    current: Any = data
    for part in field.split("."):
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def matches(document: dict[str, Any], clause: WhereClause) -> bool:
    field, op, expected = clause
    actual = _get_path(document, field)
    if op == "==":
        return actual == expected
    if op == "!=":
        return actual != expected
    if op == "<":
        return actual is not None and actual < expected
    if op == "<=":
        return actual is not None and actual <= expected
    if op == ">":
        return actual is not None and actual > expected
    if op == ">=":
        return actual is not None and actual >= expected
    if op == "in":
        return actual in expected
    if op == "array_contains":
        return isinstance(actual, list) and expected in actual
    return False


class Store(Protocol):
    async def get(self, collection: str, doc_id: str) -> Document | None: ...

    async def set(self, collection: str, doc_id: str, data: dict[str, Any]) -> None: ...

    async def update(self, collection: str, doc_id: str, data: dict[str, Any]) -> None: ...

    async def delete(self, collection: str, doc_id: str) -> None: ...

    async def query(
        self,
        collection: str,
        *,
        where: list[WhereClause] | None = None,
        order_by: tuple[str, Literal["asc", "desc"]] | None = None,
        limit: int | None = None,
    ) -> list[Document]: ...


def sort_and_limit(
    docs: list[Document],
    order_by: tuple[str, Literal["asc", "desc"]] | None,
    limit: int | None,
) -> list[Document]:
    if order_by:
        field, direction = order_by

        def key(doc: Document):
            value = _get_path(doc, field)
            return (value is None, value if value is not None else "")

        docs = sorted(docs, key=key, reverse=direction == "desc")
    if limit is not None:
        docs = docs[:limit]
    return docs
