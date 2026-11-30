import argparse
import sys
from pathlib import Path

from betterself.core.database import SessionLocal
from betterself.core.email import get_email_sender
from betterself.core.terms import TERMS_VERSION
# Tous les modèles doivent être chargés pour que SQLAlchemy résolve les relations,
# comme dans alembic/env.py.
from betterself.models import (  # noqa: F401
    consumption_models,
    food_models,
    goal_models,
    measurement_models,
    profile_models,
    recipe_models,
    target_models,
    user_models,
)
from betterself.repos.user_repo import UserRepository
from betterself.services.terms_notice_service import TermsNoticeService

"""
Avise par courriel les comptes actifs d'une modification des conditions
d'utilisation (voir services/terms_notice_service.py).

À lancer une fois, après la mise en ligne d'une nouvelle version (TERMS_VERSION
changé dans core/terms.py et frontend/src/lib/terms.ts). Le résumé des changements
est lu dans un fichier texte rédigé pour l'occasion.

Usage (depuis backend/) :
    uv run python -m betterself.scripts.notify_terms_update resume.txt --dry-run
    uv run python -m betterself.scripts.notify_terms_update resume.txt

--dry-run affiche seulement le nombre de comptes concernés, sans rien envoyer.
Relancer le script n'avise que les comptes qui n'ont pas encore accepté la version
en vigueur.
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Avise les comptes actifs d'une modification des conditions.")
    parser.add_argument("summary_file", type=Path, help="Fichier texte : résumé des changements.")
    parser.add_argument("--dry-run", action="store_true", help="Compter les comptes sans envoyer.")
    args = parser.parse_args()

    summary = args.summary_file.read_text(encoding="utf-8")
    if not summary.strip():
        sys.exit("Le fichier de résumé est vide.")

    with SessionLocal() as db:
        service = TermsNoticeService(UserRepository(db), get_email_sender())
        if args.dry_run:
            print(f"{len(service.recipients())} comptes n'ont pas accepté la version {TERMS_VERSION}.")
            return
        result = service.notify(summary)
    print(f"Avis envoyés : {result.sent}. Échecs : {result.failed}.")


if __name__ == "__main__":
    main()
