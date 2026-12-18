from __future__ import annotations

LANGUAGES: list[dict] = [
    {"id": "en", "name": "Inglês", "nativeName": "English", "code": "en", "flag": "🇬🇧", "enabled": True},
    {"id": "es", "name": "Espanhol", "nativeName": "Español", "code": "es", "flag": "🇪🇸", "enabled": True},
    {"id": "fr", "name": "Francês", "nativeName": "Français", "code": "fr", "flag": "🇫🇷", "enabled": True},
    {"id": "de", "name": "Alemão", "nativeName": "Deutsch", "code": "de", "flag": "🇩🇪", "enabled": True},
    {"id": "zh", "name": "Mandarim", "nativeName": "中文", "code": "zh", "flag": "🇨🇳", "enabled": True},
    {"id": "ja", "name": "Japonês", "nativeName": "日本語", "code": "ja", "flag": "🇯🇵", "enabled": True},
    {"id": "ar", "name": "Árabe", "nativeName": "العربية", "code": "ar", "flag": "🇸🇦", "enabled": True},
]

CEFR_LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
LEVEL_NAMES = {
    "A1": "Iniciante",
    "A2": "Básico",
    "B1": "Intermediário",
    "B2": "Intermediário avançado",
    "C1": "Avançado",
    "C2": "Proficiente",
}
LANGUAGE_NAMES = {item["id"]: item["name"] for item in LANGUAGES}
