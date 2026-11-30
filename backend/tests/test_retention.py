from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select, update

from betterself.core.terms import TERMS_VERSION
from betterself.models.email_verification_models import EmailVerificationToken
from betterself.models.password_reset_models import PasswordResetToken
from betterself.models.refresh_token_models import RefreshToken
from betterself.models.user_models import User
from betterself.repos.email_verification_repo import EmailVerificationRepository
from betterself.repos.password_reset_repo import PasswordResetRepository
from betterself.repos.login_attempt_repo import LoginAttemptRepository
from betterself.repos.refresh_token_repo import RefreshTokenRepository
from betterself.repos.user_repo import UserRepository
from betterself.services.retention_service import RetentionService
from betterself.services.terms_notice_service import TermsNoticeService
from tests.utils import (
    OTHER_USER_EMAIL,
    TEST_USER_EMAIL,
    TEST_USER_PASSWORD,
    register_and_login,
    register_payload,
)

"""
Durées de conservation (politique de confidentialité, « Où et combien de temps ») :
comptes jamais confirmés supprimés 30 jours après leur création, jetons expirés
supprimés 30 jours après leur expiration. Aussi : l'avis de modification des
conditions envoyé aux comptes actifs.
"""

NOW = datetime.now(timezone.utc)


def retention(session) -> RetentionService:
    return RetentionService(
        user_repository=UserRepository(session),
        email_verification_repository=EmailVerificationRepository(session),
        password_reset_repository=PasswordResetRepository(session),
        refresh_token_repository=RefreshTokenRepository(session),
        login_attempt_repository=LoginAttemptRepository(session),
    )


def count(session, model, **filters) -> int:
    return session.scalar(select(func.count()).select_from(model).filter_by(**filters))


def set_created_at(session, email: str, days_ago: int) -> None:
    session.execute(
        update(User).where(User.email == email).values(created_at=NOW - timedelta(days=days_ago))
    )


def register_unverified(client, email: str) -> None:
    response = client.post("/auth/register", json=register_payload(email, TEST_USER_PASSWORD))
    assert response.status_code == 202


def test_unverified_account_older_than_30_days_is_deleted(client, test_session):
    register_unverified(client, TEST_USER_EMAIL)
    set_created_at(test_session, TEST_USER_EMAIL, days_ago=31)

    result = retention(test_session).purge(NOW)

    assert result.unverified_accounts == 1
    assert count(test_session, User, email=TEST_USER_EMAIL) == 0


def test_recent_unverified_account_is_kept(client, test_session):
    register_unverified(client, TEST_USER_EMAIL)
    set_created_at(test_session, TEST_USER_EMAIL, days_ago=29)

    assert retention(test_session).purge(NOW).unverified_accounts == 0
    assert count(test_session, User, email=TEST_USER_EMAIL) == 1


# Les comptes confirmés ne sont jamais supprimés automatiquement, même anciens et inactifs.
def test_verified_account_is_never_purged(client, test_session):
    register_and_login(client)
    set_created_at(test_session, TEST_USER_EMAIL, days_ago=400)

    assert retention(test_session).purge(NOW).unverified_accounts == 0
    assert count(test_session, User, email=TEST_USER_EMAIL) == 1


@pytest.mark.parametrize("model", [EmailVerificationToken, PasswordResetToken, RefreshToken])
def test_tokens_expired_for_more_than_30_days_are_deleted(client, test_session, model):
    register_and_login(client)
    client.post("/auth/forgot-password", json={"email": TEST_USER_EMAIL})
    user_id = test_session.scalar(select(User.id).where(User.email == TEST_USER_EMAIL))
    assert count(test_session, model, user_id=user_id) >= 1

    # Expiré depuis 29 jours : conservé.
    test_session.execute(update(model).values(expires_at=NOW - timedelta(days=29)))
    retention(test_session).purge(NOW)
    assert count(test_session, model, user_id=user_id) >= 1

    # Expiré depuis 31 jours : supprimé.
    test_session.execute(update(model).values(expires_at=NOW - timedelta(days=31)))
    retention(test_session).purge(NOW)
    assert count(test_session, model, user_id=user_id) == 0
    # Le compte, lui, reste.
    assert count(test_session, User, email=TEST_USER_EMAIL) == 1


# --- Avis de modification des conditions ------------------------------------------------


def test_terms_notice_targets_active_accounts_without_current_version(client, test_session, email_sender):
    register_and_login(client)
    register_and_login(client, OTHER_USER_EMAIL, "anotherpassword")
    register_unverified(client, "nonconfirme@example.com")
    # Le premier compte a accepté une ancienne version; le second est à jour.
    test_session.execute(update(User).where(User.email == TEST_USER_EMAIL).values(terms_version="0.9"))
    email_sender.sent.clear()

    service = TermsNoticeService(UserRepository(test_session), email_sender)
    result = service.notify("Nouvelle section sur la suppression du compte.")

    assert result.sent == 1
    assert [m["to"] for m in email_sender.sent] == [TEST_USER_EMAIL]
    body = email_sender.sent[0]["body"]
    assert "Nouvelle section sur la suppression du compte." in body
    assert f"version {TERMS_VERSION}" in body
    assert "/conditions" in body


def test_terms_notice_skips_suspended_accounts(client, test_session, email_sender):
    register_and_login(client)
    test_session.execute(
        update(User).where(User.email == TEST_USER_EMAIL).values(terms_version=None, is_active=False)
    )

    service = TermsNoticeService(UserRepository(test_session), email_sender)

    assert service.recipients() == []


def test_terms_notice_requires_summary(test_session, email_sender):
    service = TermsNoticeService(UserRepository(test_session), email_sender)

    with pytest.raises(ValueError):
        service.notify("   ")
