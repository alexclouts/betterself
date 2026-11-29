from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from betterself.core.terms import TERMS_VERSION
from betterself.models.user_models import User
from tests.api_helpers import AUTH_URL
from tests.utils import TEST_USER_EMAIL, TEST_USER_PASSWORD, register_payload, registered_user

"""
Tests du consentement aux conditions d'utilisation et à la politique de confidentialité.
L'inscription exige la case cochée et la version en vigueur des conditions; la date
et la version acceptées sont enregistrées avec le compte.
"""


def get_user(session, email: str = TEST_USER_EMAIL) -> User | None:
    session.expire_all()
    return session.scalar(select(User).where(User.email == email))


# Inscription acceptée : la date d'acceptation et la version sont enregistrées.
def test_register_records_terms_acceptance(client: TestClient, test_session):
    before = datetime.now(timezone.utc)
    response = client.post(f"{AUTH_URL}/register", json=register_payload(TEST_USER_EMAIL, TEST_USER_PASSWORD))

    assert response.status_code == 202
    user = get_user(test_session)
    assert user.terms_version == TERMS_VERSION
    assert before - timedelta(seconds=1) <= user.terms_accepted_at <= datetime.now(timezone.utc)


# Case non cochée, ou champs absents (ancien client) : 422, aucun compte, aucun courriel.
@pytest.mark.parametrize(
    "changes",
    [
        {"terms_accepted": False},
        {"terms_accepted": None},
        # StrictBool : une chaîne n'est pas acceptée comme un consentement.
        {"terms_accepted": "true"},
        {"terms_accepted": "DELETE"},
        {"terms_version": "DELETE"},
        {"terms_accepted": "DELETE", "terms_version": "DELETE"},
    ],
)
def test_register_without_consent_is_refused(client: TestClient, email_sender, test_session, changes):
    payload = register_payload(TEST_USER_EMAIL, TEST_USER_PASSWORD)
    for key, value in changes.items():
        if value == "DELETE":
            del payload[key]
        else:
            payload[key] = value

    response = client.post(f"{AUTH_URL}/register", json=payload)

    assert response.status_code == 422
    assert get_user(test_session) is None
    assert email_sender.sent == []


# Le message d'erreur est en français : le frontend l'affiche tel quel.
def test_register_unchecked_terms_message(client: TestClient):
    payload = register_payload(TEST_USER_EMAIL, TEST_USER_PASSWORD) | {"terms_accepted": False}

    response = client.post(f"{AUTH_URL}/register", json=payload)

    assert response.status_code == 422
    assert "accepter les conditions d'utilisation" in response.json()["detail"][0]["msg"]


# Une autre version que celle en vigueur (page restée ouverte) est refusée.
def test_register_outdated_terms_version_is_refused(client: TestClient, test_session):
    payload = register_payload(TEST_USER_EMAIL, TEST_USER_PASSWORD) | {"terms_version": "0.9"}

    response = client.post(f"{AUTH_URL}/register", json=payload)

    assert response.status_code == 422
    assert "mises à jour" in response.json()["detail"][0]["msg"]
    assert get_user(test_session) is None


# Une réinscription d'un compte non vérifié remplace le consentement, comme le mot de passe.
def test_register_again_unverified_updates_acceptance(client: TestClient, test_session):
    client.post(f"{AUTH_URL}/register", json=register_payload(TEST_USER_EMAIL, TEST_USER_PASSWORD))
    user = get_user(test_session)
    user.terms_accepted_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    user.terms_version = "0.9"
    test_session.commit()

    client.post(f"{AUTH_URL}/register", json=register_payload(TEST_USER_EMAIL, "newpassword"))

    user = get_user(test_session)
    assert user.terms_version == TERMS_VERSION
    assert user.terms_accepted_at > datetime(2026, 1, 1, tzinfo=timezone.utc)


# Une inscription avec l'adresse d'un compte vérifié ne touche pas à son consentement.
def test_register_existing_verified_keeps_acceptance(client: TestClient, test_session, registered_user):
    user = get_user(test_session)
    accepted_at = user.terms_accepted_at

    client.post(f"{AUTH_URL}/register", json=register_payload(TEST_USER_EMAIL, "otherpassword"))

    assert get_user(test_session).terms_accepted_at == accepted_at
