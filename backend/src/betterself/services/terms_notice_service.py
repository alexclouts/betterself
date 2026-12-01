import logging
from dataclasses import dataclass

from betterself.core.config import settings
from betterself.core.email import Email, EmailSender
from betterself.core.email_template import Button, compose_email
from betterself.core.terms import TERMS_VERSION
from betterself.repos.user_repo import UserRepository

"""
Avis de modification des conditions d'utilisation (conditions, « Modifications ») :
les comptes actifs sont avisés par courriel, avec un résumé des changements, et
invités à accepter la nouvelle version à leur prochaine connexion (l'application
la leur demande tant que terms_up_to_date est faux).

L'envoi se fait à la demande de l'exploitant, après la mise en ligne de la nouvelle
version, avec le script scripts/notify_terms_update.py.
"""

logger = logging.getLogger(__name__)


@dataclass
class NoticeResult:
    sent: int
    failed: int


def build_terms_update_email(to: str, summary: str) -> Email:
    return compose_email(
        to,
        "Mise à jour des conditions d'utilisation de BetterSelf",
        heading="Nos conditions ont changé",
        paragraphs=[
            "Les conditions d'utilisation et la politique de confidentialité de BetterSelf "
            f"ont été mises à jour (version {TERMS_VERSION}).",
            "Résumé des changements :",
            summary.strip(),
        ],
        button=Button("Lire la nouvelle version", f"{settings.frontend_url}/conditions"),
        closing=[
            "À votre prochaine connexion, BetterSelf vous demandera de l'accepter avant "
            "de continuer. Vous pouvez aussi supprimer votre compte depuis votre profil.",
        ],
    )


class TermsNoticeService:
    def __init__(self, user_repository: UserRepository, email_sender: EmailSender):
        self.user_repository = user_repository
        self.email_sender = email_sender


    # Adresses des comptes à aviser : actifs, confirmés, sans la version en vigueur.
    def recipients(self) -> list[str]:
        return [user.email for user in self.user_repository.list_active_without_terms_version(TERMS_VERSION)]


    # Envoie l'avis à chaque compte concerné. Un échec n'arrête pas l'envoi aux autres;
    # il est journalisé sans l'adresse.
    def notify(self, summary: str) -> NoticeResult:
        if not summary.strip():
            raise ValueError("Le résumé des changements est obligatoire.")
        sent = failed = 0
        for email in self.recipients():
            notice = build_terms_update_email(email, summary)
            try:
                self.email_sender.send(notice.to, notice.subject, notice.text, notice.html)
                sent += 1
            except Exception:
                logger.exception("Échec de l'envoi d'un avis de modification des conditions")
                failed += 1
        return NoticeResult(sent=sent, failed=failed)
