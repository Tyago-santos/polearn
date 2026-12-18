from __future__ import annotations

from app.content.achievements import ACHIEVEMENTS
from app.content.conversation import CONVERSATION_SCENARIOS
from app.content.exercises import EXERCISES
from app.content.languages import LANGUAGES
from app.content.lessons import LESSONS
from app.content.listening import LISTENING_ITEMS
from app.content.reading import READING_TEXTS
from app.content.vocabulary import VOCABULARY
from app.content.writing import WRITING_PROMPTS
from app.store.base import Store

SEED_COLLECTIONS: list[tuple[str, list[dict]]] = [
    ("languages", LANGUAGES),
    ("lessons", LESSONS),
    ("exercises", EXERCISES),
    ("vocabulary", VOCABULARY),
    ("achievements", ACHIEVEMENTS),
    ("readingTexts", READING_TEXTS),
    ("listeningItems", LISTENING_ITEMS),
    ("writingPrompts", WRITING_PROMPTS),
    ("conversationScenarios", CONVERSATION_SCENARIOS),
]


async def seed_all(store: Store) -> dict[str, int]:
    counts: dict[str, int] = {}
    for collection, items in SEED_COLLECTIONS:
        for item in items:
            await store.set(collection, item["id"], item)
        counts[collection] = len(items)
    return counts
