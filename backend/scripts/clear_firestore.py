"""Remove todas as coleções e documentos do Firestore do projeto configurado.

Uso:
    cd backend
    .venv/bin/python -m scripts.clear_firestore --yes

Requer credenciais do Firebase Admin SDK (conta de serviço ou ADC), pois a
configuração web pública do Firebase não tem permissão administrativa.
"""

from __future__ import annotations

import argparse

from app.config import Settings
from app.core.firebase import ensure_firebase_app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project-id",
        default=None,
        help="ID do projeto Firebase (padrão: FIREBASE_PROJECT_ID do .env ou stars-fe2bb).",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirma a exclusão irreversível de todos os dados do Firestore.",
    )
    args = parser.parse_args()

    if not args.yes:
        parser.error(
            "Operação irreversível. Rode novamente com --yes para apagar todas as coleções."
        )

    from firebase_admin import firestore

    env_settings = Settings()
    project_id = args.project_id or env_settings.firebase_project_id or "stars-fe2bb"
    settings = env_settings.model_copy(update={"firebase_project_id": project_id})

    ensure_firebase_app(settings)
    db = firestore.client()
    collections = list(db.collections())
    if not collections:
        print(f"Nenhuma coleção encontrada em {project_id}.")
        return

    total = 0
    for collection in collections:
        deleted = db.recursive_delete(collection)
        total += deleted
        print(f"Coleção '{collection.id}': {deleted} documento(s) apagado(s).")

    print(f"Banco '{project_id}' limpo: {total} documento(s) apagado(s).")


if __name__ == "__main__":
    main()
