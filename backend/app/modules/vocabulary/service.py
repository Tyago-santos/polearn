from __future__ import annotations

from datetime import timedelta
from typing import Any

from app.content.languages import CEFR_LEVELS, LANGUAGE_NAMES
from app.context import AppContext
from app.core.errors import BadRequestError, NotFoundError
from app.core.ids import new_id, pair_id
from app.core.time import to_iso
from app.modules.gamification.service import level_info, record_activity
from app.modules.users.service import language_by_id

GRADE_QUALITY = {
    "again": 2,
    "hard": 3,
    "good": 4,
    "easy": 5,
}

_CARD_SNAPSHOT_FIELDS = (
    "word",
    "translation",
    "pronunciation",
    "definition",
    "examples",
    "category",
    "level",
)


def _card_from_doc(doc: dict[str, Any]) -> dict[str, Any]:
    vocabulary_id = doc.get("vocabularyId") or doc["id"]
    return {
        "id": vocabulary_id,
        "vocabularyId": vocabulary_id,
        "languageId": doc.get("languageId"),
        "word": doc.get("word"),
        "translation": doc.get("translation"),
        "pronunciation": doc.get("pronunciation"),
        "definition": doc.get("definition"),
        "examples": doc.get("examples") or [],
        "category": doc.get("category") or "Geral",
        "level": doc.get("level") or "A1",
        "masteryLevel": int(doc.get("masteryLevel", 0)),
        "easeFactor": float(doc.get("easeFactor", 2.5)),
        "intervalDays": float(doc.get("intervalDays", 0)),
        "repetitions": int(doc.get("repetitions", 0)),
        "reviewCount": int(doc.get("reviewCount", 0)),
        "nextReviewAt": doc.get("nextReviewAt"),
        "lastReviewedAt": doc.get("lastReviewedAt"),
        "favorite": bool(doc.get("favorite", False)),
        "learned": bool(doc.get("learned", False)),
        "custom": bool(doc.get("custom", False)),
        "createdAt": doc.get("createdAt"),
        "updatedAt": doc.get("updatedAt"),
    }


def _catalog_public(doc: dict[str, Any], saved_ids: set[str]) -> dict[str, Any]:
    return {
        "id": doc["id"],
        "vocabularyId": doc["id"],
        "languageId": doc.get("languageId"),
        "word": doc.get("word"),
        "translation": doc.get("translation"),
        "pronunciation": doc.get("pronunciation"),
        "definition": doc.get("definition"),
        "examples": doc.get("examples") or [],
        "category": doc.get("category") or "Geral",
        "level": doc.get("level") or "A1",
        "saved": doc["id"] in saved_ids,
    }


def _matches_filters(item: dict[str, Any], level: str | None, category: str | None, search: str | None) -> bool:
    if level and item.get("level") != level:
        return False
    if category and (item.get("category") or "").lower() != category.lower():
        return False
    if search:
        needle = search.strip().lower()
        haystack = " ".join(
            str(item.get(field) or "") for field in ("word", "translation", "definition", "category")
        ).lower()
        if needle not in haystack:
            return False
    return True


async def _user_items(ctx: AppContext, user_id: str) -> list[dict[str, Any]]:
    return await ctx.store.query("userVocabulary", where=[("userId", "==", user_id)])


async def get_vocabulary(
    ctx: AppContext,
    user: dict[str, Any],
    *,
    language_id: str | None = None,
    level: str | None = None,
    category: str | None = None,
    search: str | None = None,
    favorites_only: bool = False,
) -> dict[str, Any]:
    lang_id = language_id or user.get("activeLanguageId")
    if not lang_id:
        raise BadRequestError("Selecione um idioma para continuar.", code="language_not_selected")
    language = language_by_id(lang_id)
    if not language:
        raise NotFoundError("Idioma não encontrado.")

    my_docs = [doc for doc in await _user_items(ctx, user["id"]) if doc.get("languageId") == lang_id]
    saved_ids = {doc.get("vocabularyId") or doc["id"] for doc in my_docs}
    my_items = [_card_from_doc(doc) for doc in my_docs]
    if favorites_only:
        my_items = [item for item in my_items if item["favorite"]]
    my_items = [
        item
        for item in my_items
        if _matches_filters(item, level, category, search)
    ]
    my_items.sort(key=lambda item: item["word"] or "")
    my_items.sort(key=lambda item: item["updatedAt"] or "", reverse=True)
    my_items.sort(key=lambda item: not item["favorite"])

    catalog_raw = await ctx.store.query(
        "vocabulary", where=[("languageId", "==", lang_id)]
    )
    catalog = [
        _catalog_public(doc, saved_ids)
        for doc in catalog_raw
        if _matches_filters(doc, level, category, search)
    ]
    catalog.sort(key=lambda item: (item["level"], item["category"], item["word"] or ""))

    all_my_lang = [_card_from_doc(doc) for doc in my_docs]
    now = ctx.now_iso()
    due_count = len([item for item in all_my_lang if not item["nextReviewAt"] or item["nextReviewAt"] <= now])
    categories = sorted({item["category"] for item in catalog if item.get("category")})
    my_categories = sorted({item["category"] for item in all_my_lang if item.get("category")})

    return {
        "language": {
            "id": language["id"],
            "name": LANGUAGE_NAMES.get(lang_id, language.get("name")),
            "flag": language.get("flag"),
        },
        "catalog": catalog,
        "myVocabulary": my_items,
        "categories": sorted(set(categories) | set(my_categories)),
        "stats": {
            "total": len(all_my_lang),
            "favorites": len([item for item in all_my_lang if item["favorite"]]),
            "learned": len([item for item in all_my_lang if item["learned"]]),
            "due": due_count,
        },
    }


async def save_catalog_word(
    ctx: AppContext, user: dict[str, Any], vocabulary_id: str
) -> dict[str, Any]:
    word = await ctx.store.get("vocabulary", vocabulary_id)
    if not word or word.get("status", "published") != "published":
        raise NotFoundError("Palavra não encontrada no catálogo.")
    existing = await ctx.store.get(
        "userVocabulary", pair_id(user["id"], vocabulary_id)
    )
    if existing:
        return {"item": _card_from_doc(existing), "alreadySaved": True}
    now = ctx.now_iso()
    item = {
        "userId": user["id"],
        "vocabularyId": vocabulary_id,
        "languageId": word.get("languageId"),
        **{field: word.get(field) for field in _CARD_SNAPSHOT_FIELDS},
        "custom": False,
        "masteryLevel": 0,
        "easeFactor": 2.5,
        "intervalDays": 0,
        "repetitions": 0,
        "reviewCount": 0,
        "nextReviewAt": now,
        "lastReviewedAt": None,
        "favorite": False,
        "learned": False,
        "createdAt": now,
        "updatedAt": now,
    }
    item["examples"] = list(item.get("examples") or [])
    await ctx.store.set(
        "userVocabulary", pair_id(user["id"], vocabulary_id), item
    )
    return {"item": _card_from_doc({**item, "id": vocabulary_id}), "alreadySaved": False}


async def add_custom_word(
    ctx: AppContext, user: dict[str, Any], data: dict[str, Any]
) -> dict[str, Any]:
    lang_id = data.get("languageId") or user.get("activeLanguageId")
    if not lang_id:
        raise BadRequestError("Selecione um idioma para continuar.", code="language_not_selected")
    language = language_by_id(lang_id)
    if not language:
        raise NotFoundError("Idioma não encontrado.")
    level = data.get("level") or user.get("currentLevel") or "A1"
    if level not in CEFR_LEVELS:
        raise BadRequestError("Nível inválido.")
    word_text = str(data.get("word", "")).strip()
    translation = str(data.get("translation", "")).strip()
    if not word_text or not translation:
        raise BadRequestError("Informe a palavra e a tradução.")
    existing = await _user_items(ctx, user["id"])
    duplicate = next(
        (
            doc
            for doc in existing
            if doc.get("languageId") == lang_id
            and str(doc.get("word", "")).strip().lower() == word_text.lower()
        ),
        None,
    )
    if duplicate:
        return {"item": _card_from_doc(duplicate), "alreadySaved": True}
    vocabulary_id = f"custom-{new_id()}"
    now = ctx.now_iso()
    item = {
        "userId": user["id"],
        "vocabularyId": vocabulary_id,
        "languageId": lang_id,
        "word": word_text,
        "translation": translation,
        "pronunciation": (data.get("pronunciation") or "").strip() or None,
        "definition": (data.get("definition") or "").strip() or None,
        "examples": [str(e).strip() for e in (data.get("examples") or []) if str(e).strip()][:5],
        "category": (data.get("category") or "Personalizado").strip() or "Personalizado",
        "level": level,
        "custom": True,
        "masteryLevel": 0,
        "easeFactor": 2.5,
        "intervalDays": 0,
        "repetitions": 0,
        "reviewCount": 0,
        "nextReviewAt": now,
        "lastReviewedAt": None,
        "favorite": False,
        "learned": False,
        "createdAt": now,
        "updatedAt": now,
    }
    await ctx.store.set("userVocabulary", pair_id(user["id"], vocabulary_id), item)
    return {"item": _card_from_doc({**item, "id": vocabulary_id}), "alreadySaved": False}


async def _get_user_item(ctx: AppContext, user_id: str, vocabulary_id: str) -> dict[str, Any]:
    doc = await ctx.store.get("userVocabulary", pair_id(user_id, vocabulary_id))
    if not doc:
        raise NotFoundError("Palavra não encontrada no seu vocabulário.")
    return doc


async def update_user_item(
    ctx: AppContext, user: dict[str, Any], vocabulary_id: str, data: dict[str, Any]
) -> dict[str, Any]:
    item = await _get_user_item(ctx, user["id"], vocabulary_id)
    if "favorite" in data and data["favorite"] is not None:
        item["favorite"] = bool(data["favorite"])
    if "translation" in data and data["translation"]:
        item["translation"] = str(data["translation"]).strip()
    item["updatedAt"] = ctx.now_iso()
    payload = {k: v for k, v in item.items() if k != "id"}
    await ctx.store.set("userVocabulary", pair_id(user["id"], vocabulary_id), payload)
    return {"item": _card_from_doc({**item, "id": vocabulary_id})}


async def delete_user_item(ctx: AppContext, user: dict[str, Any], vocabulary_id: str) -> dict[str, Any]:
    await _get_user_item(ctx, user["id"], vocabulary_id)
    await ctx.store.delete("userVocabulary", pair_id(user["id"], vocabulary_id))
    return {"deleted": True, "vocabularyId": vocabulary_id}


async def get_review_cards(
    ctx: AppContext, user: dict[str, Any], *, language_id: str | None = None, limit: int = 20
) -> dict[str, Any]:
    lang_id = language_id or user.get("activeLanguageId")
    if not lang_id:
        raise BadRequestError("Selecione um idioma para continuar.", code="language_not_selected")
    now = ctx.now_iso()
    docs = [
        doc
        for doc in await _user_items(ctx, user["id"])
        if doc.get("languageId") == lang_id
    ]
    due = [doc for doc in docs if not doc.get("nextReviewAt") or doc["nextReviewAt"] <= now]
    due.sort(key=lambda doc: doc.get("nextReviewAt") or "")
    due_cards = [_card_from_doc(doc) for doc in due[:limit]]
    upcoming = sorted(
        [doc for doc in docs if doc.get("nextReviewAt") and doc["nextReviewAt"] > now],
        key=lambda doc: doc["nextReviewAt"],
    )
    return {
        "languageId": lang_id,
        "cards": due_cards,
        "totalDue": len(due),
        "totalSaved": len(docs),
        "nextReviewAt": upcoming[0]["nextReviewAt"] if upcoming and not due else None,
        "xpForCompletion": ctx.settings.xp_review,
    }


def _apply_sm2(item: dict[str, Any], quality: int, now: Any) -> None:
    ease = float(item.get("easeFactor", 2.5))
    repetitions = int(item.get("repetitions", 0))
    interval = float(item.get("intervalDays", 0))
    mastery = int(item.get("masteryLevel", 0))

    if quality < 3:
        repetitions = 0
        interval = 0.007  # ~10 minutos para revisar novamente
        mastery = int(round(mastery * 0.6))
    else:
        if repetitions == 0:
            interval = 1
        elif repetitions == 1:
            interval = 6
        else:
            interval = max(1, round(interval * ease))
        if quality == 3:
            interval = max(1, round(interval * 0.8))
        repetitions += 1
        mastery = int(round(mastery + (100 - mastery) * (0.35 if quality == 5 else 0.25)))

    ease = ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    ease = max(1.3, round(ease, 3))
    mastery = max(0, min(100, mastery))

    item["easeFactor"] = ease
    item["repetitions"] = repetitions
    item["intervalDays"] = interval
    item["masteryLevel"] = mastery
    item["learned"] = mastery >= 70
    item["reviewCount"] = int(item.get("reviewCount", 0)) + 1
    item["lastReviewedAt"] = to_iso(now)
    item["nextReviewAt"] = to_iso(now + timedelta(days=interval))
    item["updatedAt"] = to_iso(now)


async def review_card(
    ctx: AppContext, user: dict[str, Any], vocabulary_id: str, grade: str
) -> dict[str, Any]:
    if grade not in GRADE_QUALITY:
        raise BadRequestError("Avaliação inválida. Use again, hard, good ou easy.")
    item = await _get_user_item(ctx, user["id"], vocabulary_id)
    before = int(item.get("masteryLevel", 0))
    before_next = item.get("nextReviewAt")
    _apply_sm2(item, GRADE_QUALITY[grade], ctx.now())
    payload = {k: v for k, v in item.items() if k != "id"}
    await ctx.store.set("userVocabulary", pair_id(user["id"], vocabulary_id), payload)

    # Contabiliza o cartão revisado (pode concluir desafios/conquistas de flashcards)
    activity = await record_activity(
        ctx,
        user,
        base_xp=0,
        counters={"flashcards": 1},
        language_id=item.get("languageId"),
    )
    return {
        "item": _card_from_doc({**item, "id": vocabulary_id}),
        "masteryBefore": before,
        "masteryAfter": item["masteryLevel"],
        "nextReviewAt": item["nextReviewAt"],
        "previousNextReviewAt": before_next,
        "xp": activity,
        "level": level_info(activity["totalXP"]),
    }


async def complete_review(
    ctx: AppContext, user: dict[str, Any], *, language_id: str | None, reviewed_count: int
) -> dict[str, Any]:
    if reviewed_count <= 0:
        raise BadRequestError("Revise ao menos um cartão antes de finalizar.")
    today = ctx.today()
    lang_id = language_id or user.get("activeLanguageId")
    awarded_review_xp = user.get("lastReviewXpDate") != today
    base_xp = ctx.settings.xp_review if awarded_review_xp else 0
    if awarded_review_xp:
        user["lastReviewXpDate"] = today
    activity = await record_activity(ctx, user, base_xp=base_xp, language_id=lang_id)
    return {
        "reviewedCount": reviewed_count,
        "xpAwardedForReview": awarded_review_xp,
        "xp": activity,
        "level": level_info(activity["totalXP"]),
    }
