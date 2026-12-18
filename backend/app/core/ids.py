from __future__ import annotations

import uuid


def new_id() -> str:
    return uuid.uuid4().hex


def pair_id(user_id: str, other_id: str) -> str:
    return f"{user_id}_{other_id}"
