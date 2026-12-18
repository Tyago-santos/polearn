from __future__ import annotations

import json
import os

from app.config import Settings
from app.core.errors import AppError


def ensure_firebase_app(settings: Settings):
    """Inicializa (uma única vez) o app padrão do Firebase Admin SDK."""
    import firebase_admin
    from firebase_admin import credentials

    if firebase_admin._apps:
        return firebase_admin.get_app()

    options: dict[str, str] = {}
    if settings.firebase_project_id:
        options["projectId"] = settings.firebase_project_id

    emulator = bool(
        os.environ.get("FIRESTORE_EMULATOR_HOST") or os.environ.get("FIREBASE_AUTH_EMULATOR_HOST")
    )
    credential = None
    try:
        if settings.firebase_service_account_json:
            credential = credentials.Certificate(json.loads(settings.firebase_service_account_json))
        elif settings.firebase_service_account_path:
            credential = credentials.Certificate(settings.firebase_service_account_path)
        elif emulator:
            from google.auth.credentials import AnonymousCredentials

            credential = AnonymousCredentials()
        else:
            credential = credentials.ApplicationDefault()
        return firebase_admin.initialize_app(credential, options)
    except Exception as exc:  # pragma: no cover - depende do ambiente
        raise AppError(
            "Não foi possível inicializar o Firebase Admin SDK. Configure as credenciais de serviço.",
            code="firebase_not_configured",
            status_code=503,
            details=str(exc),
        ) from exc
