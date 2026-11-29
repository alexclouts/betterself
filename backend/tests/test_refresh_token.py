"""
Jetons de rafraîchissement : cookie HttpOnly, rotation, délai de grâce entre onglets,
détection de réutilisation, déconnexion et fermeture des sessions après un nouveau mot de passe.

Le cookie est Secure : le client de test (http://testserver) ne le renverrait pas de
lui-même. Les tests le lisent dans la réponse et l'envoient explicitement.
"""
import re
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select, update

from betterself.core.config import settings
from betterself.models.refresh_token_models import RefreshToken
from betterself.models.user_models import User
from tests.utils import (
    TEST_USER_EMAIL,
    TEST_USER_PASSWORD,
    auth_headers,
    last_verification_token,
    register_and_verify,
    register_payload,
    registered_user,  # noqa: F401 (fixture)
)

COOKIE = settings.refresh_cookie_name


def login(client: TestClient, email: str = TEST_USER_EMAIL, password: str = TEST_USER_PASSWORD):
    response = client.post("/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return response


# Jeton de rafraîchissement placé dans le cookie d'une réponse.
def cookie_from(response) -> str:
    token = response.cookies.get(COOKIE)
    assert token, f"Aucun cookie {COOKIE} dans la réponse"
    return token


def refresh(client: TestClient, token: str | None):
    client.cookies.clear()
    headers = {"Cookie": f"{COOKIE}={token}"} if token else {}
    return client.post("/auth/refresh", headers=headers)


def set_cookie_header(response) -> str:
    return response.headers.get("set-cookie", "")


def test_login_sets_httponly_refresh_cookie(client: TestClient, registered_user):
    response = login(client)

    header = set_cookie_header(response).lower()
    assert f"{COOKIE}=" in header
    assert "httponly" in header
    assert "secure" in header
    assert "samesite=lax" in header
    assert "path=/" in header
    assert f"max-age={settings.refresh_token_expire_days * 86400}" in header
    # Le jeton n'apparaît jamais dans le corps : seul le jeton d'accès y est.
    assert cookie_from(response) not in response.text


def test_verify_email_opens_a_session(client: TestClient):
    client.post("/auth/register", json=register_payload(TEST_USER_EMAIL, TEST_USER_PASSWORD))
    token = last_verification_token(client, TEST_USER_EMAIL)

    response = client.post("/auth/verify-email", json={"token": token, "password": TEST_USER_PASSWORD})

    assert response.status_code == 200
    assert refresh(client, cookie_from(response)).status_code == 200


def test_refresh_returns_access_token_and_rotates_cookie(client: TestClient, registered_user):
    first = cookie_from(login(client))

    response = refresh(client, first)

    assert response.status_code == 200
    access_token = response.json()["access_token"]
    assert client.get("/users/me", headers=auth_headers(access_token)).status_code == 200
    second = cookie_from(response)
    assert second != first
    # Le nouveau jeton fonctionne à son tour.
    assert refresh(client, second).status_code == 200


def test_refresh_without_cookie(client: TestClient):
    response = refresh(client, None)

    assert response.status_code == 401
    assert response.json()["detail"] == "Votre session a expiré. Veuillez vous reconnecter."


def test_refresh_unknown_token_clears_cookie(client: TestClient):
    response = refresh(client, "jeton-inconnu")

    assert response.status_code == 401
    header = set_cookie_header(response).lower()
    assert f"{COOKIE}=" in header and "max-age=0" in header


def test_reuse_within_grace_period_gives_access_without_new_cookie(client: TestClient, registered_user):
    first = cookie_from(login(client))
    assert refresh(client, first).status_code == 200

    # Second onglet qui rafraîchit au même moment avec l'ancien cookie.
    response = refresh(client, first)

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert COOKIE not in set_cookie_header(response)


def test_reuse_after_grace_period_revokes_the_whole_session(client: TestClient, test_session, registered_user):
    first = cookie_from(login(client))
    second = cookie_from(refresh(client, first))

    # Le premier jeton a été remplacé il y a plus longtemps que le délai de grâce.
    past = datetime.now(timezone.utc) - timedelta(seconds=settings.refresh_token_reuse_grace_seconds + 5)
    test_session.execute(update(RefreshToken).where(RefreshToken.used_at.is_not(None)).values(used_at=past))

    assert refresh(client, first).status_code == 401
    # Le jeton légitime le plus récent est révoqué lui aussi : la session est fermée.
    assert refresh(client, second).status_code == 401


def test_expired_refresh_token(client: TestClient, test_session, registered_user):
    token = cookie_from(login(client))
    past = datetime.now(timezone.utc) - timedelta(seconds=1)
    test_session.execute(update(RefreshToken).values(expires_at=past))

    assert refresh(client, token).status_code == 401


def test_refresh_extends_expiration(client: TestClient, test_session, registered_user):
    token = cookie_from(login(client))
    soon = datetime.now(timezone.utc) + timedelta(days=1)
    test_session.execute(update(RefreshToken).values(expires_at=soon))

    refresh(client, token)

    newest = test_session.scalar(select(RefreshToken).order_by(RefreshToken.created_at.desc()).limit(1))
    remaining = newest.expires_at - datetime.now(timezone.utc)
    assert remaining > timedelta(days=settings.refresh_token_expire_days - 1)


def test_inactive_user_cannot_refresh(client: TestClient, test_session, registered_user):
    token = cookie_from(login(client))
    test_session.execute(update(User).where(User.email == TEST_USER_EMAIL).values(is_active=False))

    assert refresh(client, token).status_code == 401


def test_logout_revokes_session_and_clears_cookie(client: TestClient, registered_user):
    token = cookie_from(login(client))

    client.cookies.clear()
    response = client.post("/auth/logout", headers={"Cookie": f"{COOKIE}={token}"})

    assert response.status_code == 204
    assert "max-age=0" in set_cookie_header(response).lower()
    assert refresh(client, token).status_code == 401


def test_logout_without_cookie(client: TestClient):
    client.cookies.clear()
    assert client.post("/auth/logout").status_code == 204


def test_logout_closes_only_its_own_session(client: TestClient, registered_user):
    phone = cookie_from(login(client))
    computer = cookie_from(login(client))

    client.cookies.clear()
    client.post("/auth/logout", headers={"Cookie": f"{COOKIE}={phone}"})

    assert refresh(client, phone).status_code == 401
    assert refresh(client, computer).status_code == 200


def test_password_reset_revokes_all_sessions(client: TestClient, email_sender, registered_user):
    phone = cookie_from(login(client))
    computer = cookie_from(login(client))

    client.post("/auth/forgot-password", json={"email": TEST_USER_EMAIL})
    reset_token = re.search(r"reset-password\?token=([\w-]+)", email_sender.sent[-1]["body"]).group(1)
    response = client.post("/auth/reset-password", json={"token": reset_token, "password": "nouveaupass1"})

    assert response.status_code == 200
    assert refresh(client, phone).status_code == 401
    assert refresh(client, computer).status_code == 401
    # La session ouverte par la réinitialisation fonctionne.
    assert refresh(client, cookie_from(response)).status_code == 200


def test_only_hash_is_stored(client: TestClient, test_session, registered_user):
    token = cookie_from(login(client))

    stored = test_session.scalars(select(RefreshToken.token_hash)).all()
    assert token not in stored
    assert all(len(value) == 64 for value in stored)


def test_unverified_account_cannot_refresh(client: TestClient, test_session):
    register_and_verify(client, TEST_USER_EMAIL, TEST_USER_PASSWORD)
    token = cookie_from(login(client))
    test_session.execute(update(User).where(User.email == TEST_USER_EMAIL).values(email_verified_at=None))

    assert refresh(client, token).status_code == 401
