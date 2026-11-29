import re
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import select

from betterself.core.config import settings
from betterself.core.security import hash_email_token
from betterself.models.password_reset_models import PasswordResetToken
from betterself.models.user_models import User
from betterself.routers.auth_router import CHECK_INBOX_MESSAGE
from tests.api_helpers import AUTH_URL
from tests.utils import TEST_USER_EMAIL, TEST_USER_PASSWORD, auth_headers, register_payload, registered_user

"""
Tests du mot de passe oublié : demande du lien par courriel, puis choix d'un
nouveau mot de passe avec le jeton reçu.
"""


def forgot(client: TestClient, email: str = TEST_USER_EMAIL):
    return client.post(f"{AUTH_URL}/forgot-password", json={"email": email})


def reset(client: TestClient, token: str, password: str = "newpassword"):
    return client.post(f"{AUTH_URL}/reset-password", json={"token": token, "password": password})


def login_status(client: TestClient, password: str, email: str = TEST_USER_EMAIL) -> int:
    response = client.post(f"{AUTH_URL}/login", data={"username": email, "password": password})
    return response.status_code


# Jeton du dernier lien de réinitialisation reçu par l'adresse.
def last_reset_token(email_sender, email: str = TEST_USER_EMAIL) -> str:
    for message in reversed(email_sender.sent):
        match = re.search(r"reset-password\?token=([\w-]+)", message["body"])
        if message["to"] == email and match:
            return match.group(1)
    raise AssertionError(f"Aucun lien de réinitialisation envoyé à {email}")


# Vieillit le dernier jeton pour passer le délai minimal entre deux demandes.
def age_latest_token(test_session):
    stored = test_session.scalar(
        select(PasswordResetToken).order_by(PasswordResetToken.created_at.desc()).limit(1)
    )
    stored.created_at -= timedelta(seconds=settings.password_reset_resend_seconds + 1)
    test_session.commit()


def test_forgot_password_sends_link(client: TestClient, email_sender, test_session, registered_user):
    sent_before = len(email_sender.sent)
    response = forgot(client, "Test@Example.com")

    assert response.status_code == 202
    assert response.json() == {"message": CHECK_INBOX_MESSAGE}
    assert len(email_sender.sent) == sent_before + 1
    assert email_sender.sent[-1]["to"] == TEST_USER_EMAIL
    assert f"{settings.frontend_url}/reset-password?token=" in email_sender.sent[-1]["body"]

    # Seul le hash du jeton est stocké
    token = last_reset_token(email_sender)
    stored = test_session.scalar(select(PasswordResetToken))
    assert stored.token_hash == hash_email_token(token)


# Adresse inconnue : même réponse, aucun courriel.
def test_forgot_password_unknown_email(client: TestClient, email_sender):
    response = forgot(client, "unknown@example.com")

    assert response.status_code == 202
    assert response.json() == {"message": CHECK_INBOX_MESSAGE}
    assert email_sender.sent == []


def test_forgot_password_inactive_account(client: TestClient, email_sender, test_session, registered_user):
    user = test_session.scalar(select(User).where(User.email == TEST_USER_EMAIL))
    user.is_active = False
    test_session.commit()
    sent_before = len(email_sender.sent)

    assert forgot(client).status_code == 202
    assert len(email_sender.sent) == sent_before


def test_forgot_password_rate_limited(client: TestClient, email_sender, registered_user):
    forgot(client)
    sent_before = len(email_sender.sent)

    response = forgot(client)
    assert response.status_code == 202
    assert response.json() == {"message": CHECK_INBOX_MESSAGE}
    assert len(email_sender.sent) == sent_before


# Une nouvelle demande annule le lien précédent.
def test_forgot_password_replaces_token(client: TestClient, email_sender, test_session, registered_user):
    forgot(client)
    old_token = last_reset_token(email_sender)
    age_latest_token(test_session)

    forgot(client)
    new_token = last_reset_token(email_sender)

    assert new_token != old_token
    assert reset(client, old_token).status_code == 400
    assert reset(client, new_token).status_code == 200


def test_reset_password_success(client: TestClient, email_sender, registered_user):
    forgot(client)
    token = last_reset_token(email_sender)

    response = reset(client, token, "brandnewpass")
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]

    # L'ancien mot de passe ne fonctionne plus, le nouveau oui.
    assert login_status(client, TEST_USER_PASSWORD) == 401
    assert login_status(client, "brandnewpass") == 200


def test_reset_password_token_single_use(client: TestClient, email_sender, registered_user):
    forgot(client)
    token = last_reset_token(email_sender)
    reset(client, token, "brandnewpass")

    response = reset(client, token, "anotherpass")
    assert response.status_code == 400
    assert login_status(client, "brandnewpass") == 200


def test_reset_password_unknown_token(client: TestClient):
    response = reset(client, "jeton-invente")
    assert response.status_code == 400
    assert response.json()["detail"] == "Ce lien de réinitialisation est invalide ou expiré."


def test_reset_password_expired_token(client: TestClient, email_sender, test_session, registered_user):
    forgot(client)
    token = last_reset_token(email_sender)
    stored = test_session.scalar(select(PasswordResetToken))
    stored.expires_at = stored.created_at - timedelta(seconds=1)
    test_session.commit()

    assert reset(client, token).status_code == 400
    assert login_status(client, TEST_USER_PASSWORD) == 200


# Un jeton de vérification du courriel ne permet pas de changer le mot de passe.
def test_reset_password_rejects_verification_token(client: TestClient, email_sender):
    client.post(f"{AUTH_URL}/register", json=register_payload(TEST_USER_EMAIL, TEST_USER_PASSWORD))
    match = re.search(r"verify-email\?token=([\w-]+)", email_sender.sent[-1]["body"])

    assert reset(client, match.group(1)).status_code == 400


def test_reset_password_too_short(client: TestClient, email_sender, registered_user):
    forgot(client)
    token = last_reset_token(email_sender)

    assert reset(client, token, "short").status_code == 422
    # Le jeton reste utilisable après une requête invalide.
    assert reset(client, token, "longenough").status_code == 200


# Le lien prouve que la personne contrôle l'adresse : le compte devient vérifié,
# et le mot de passe choisi par quelqu'un qui aurait inscrit l'adresse avant elle ne fonctionne plus.
def test_reset_password_verifies_unverified_account(client: TestClient, email_sender, test_session):
    client.post(f"{AUTH_URL}/register", json=register_payload(TEST_USER_EMAIL, "intruderpass"))
    assert login_status(client, "intruderpass") == 403

    forgot(client)
    assert reset(client, last_reset_token(email_sender), "ownerpassword").status_code == 200

    user = test_session.scalar(select(User).where(User.email == TEST_USER_EMAIL))
    assert user.email_verified_at is not None
    assert login_status(client, "intruderpass") == 401
    assert login_status(client, "ownerpassword") == 200


# La réinitialisation ferme les sessions ouvertes : un jeton d'accès émis avant
# est refusé, celui retourné par la réinitialisation fonctionne.
def test_reset_password_revokes_existing_sessions(client: TestClient, email_sender, test_session, registered_user):
    login = client.post(f"{AUTH_URL}/login", data={"username": TEST_USER_EMAIL, "password": TEST_USER_PASSWORD})
    old_access = login.json()["access_token"]
    assert client.get("/users/me", headers=auth_headers(old_access)).status_code == 200

    forgot(client)
    response = reset(client, last_reset_token(email_sender), "brandnewpass")
    new_access = response.json()["access_token"]

    # Simule un jeton émis une seconde avant le changement (iat est en secondes entières).
    user = test_session.scalar(select(User).where(User.email == TEST_USER_EMAIL))
    assert user.password_changed_at is not None
    expired = jwt.encode(
        {"sub": str(user.id), "iat": user.password_changed_at - timedelta(seconds=1),
         "exp": user.password_changed_at + timedelta(minutes=5)},
        settings.secret_key, algorithm=settings.algorithm,
    )

    assert client.get("/users/me", headers=auth_headers(expired)).status_code == 401
    assert client.get("/users/me", headers=auth_headers(new_access)).status_code == 200
    # /users/me passe par core.dependencies.get_current_user ; ce résumé passe par
    # auth_router.read_current_user. Les deux refusent l'ancien jeton.
    summary = f"/food-consumptions/summary?date={datetime.now(timezone.utc).date()}"
    assert client.get(summary, headers=auth_headers(expired)).status_code == 401
    assert client.get(summary, headers=auth_headers(new_access)).status_code == 200


# Un jeton sans date d'émission (émis avant l'ajout de iat) est refusé après une réinitialisation.
def test_reset_password_revokes_tokens_without_iat(client: TestClient, email_sender, test_session, registered_user):
    user = test_session.scalar(select(User).where(User.email == TEST_USER_EMAIL))
    legacy = jwt.encode(
        {"sub": str(user.id), "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        settings.secret_key, algorithm=settings.algorithm,
    )
    assert client.get("/users/me", headers=auth_headers(legacy)).status_code == 200

    forgot(client)
    reset(client, last_reset_token(email_sender), "brandnewpass")

    assert client.get("/users/me", headers=auth_headers(legacy)).status_code == 401
