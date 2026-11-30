from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import select

from betterself.core.config import settings
from betterself.models.login_attempt_models import LoginAttempt
from betterself.repos.login_attempt_repo import LoginAttemptRepository
from betterself.services.login_throttle_service import hash_login_email, retry_delay
from tests.api_helpers import AUTH_URL
from tests.utils import registered_user  # noqa: F401

"""
Tests de la limite des tentatives de connexion : 5 essais libres, puis une attente
obligatoire avant chaque essai additionnel.
"""

EMAIL = "test@example.com"


def login(client: TestClient, password: str, email: str = EMAIL):
    return client.post(f"{AUTH_URL}/login", data={"username": email, "password": password})


def attempt_row(test_session, email: str = EMAIL) -> LoginAttempt | None:
    return test_session.scalar(
        select(LoginAttempt).where(LoginAttempt.email_hash == hash_login_email(email))
    )


# Simule le passage du temps : recule les dates de la ligne de `delta`.
def move_back_in_time(test_session, delta: timedelta, email: str = EMAIL) -> None:
    row = attempt_row(test_session, email)
    row.last_attempt_at -= delta
    if row.blocked_until is not None:
        row.blocked_until -= delta
    test_session.flush()


def test_five_attempts_are_free(client: TestClient, registered_user):
    for _ in range(settings.login_max_attempts):
        assert login(client, "wrongpassword").status_code == 401


def test_sixth_attempt_must_wait(client: TestClient, registered_user):
    for _ in range(settings.login_max_attempts):
        login(client, "wrongpassword")

    # Même avec le bon mot de passe : l'attente s'applique à toute tentative.
    response = login(client, "testpassword")

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "30"
    assert response.json() == {
        "detail": "Trop de tentatives de connexion. Réessayez dans 30 secondes."
    }


def test_attempt_allowed_after_waiting(client: TestClient, registered_user, test_session):
    for _ in range(settings.login_max_attempts):
        login(client, "wrongpassword")

    move_back_in_time(test_session, timedelta(seconds=30))

    assert login(client, "testpassword").status_code == 200


def test_wait_doubles_with_each_additional_attempt(client: TestClient, registered_user, test_session):
    for _ in range(settings.login_max_attempts):
        login(client, "wrongpassword")
    move_back_in_time(test_session, timedelta(seconds=30))

    # Sixième tentative : permise, mais la suivante attend deux fois plus longtemps.
    assert login(client, "wrongpassword").status_code == 401
    response = login(client, "wrongpassword")

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
    assert response.json()["detail"].endswith("Réessayez dans 1 minute.")


def test_refused_attempt_does_not_count(client: TestClient, registered_user, test_session):
    for _ in range(settings.login_max_attempts):
        login(client, "wrongpassword")
    login(client, "wrongpassword")
    login(client, "wrongpassword")

    assert attempt_row(test_session).attempt_count == settings.login_max_attempts


def test_delay_is_capped():
    assert retry_delay(settings.login_max_attempts - 1) == timedelta(0)
    assert retry_delay(settings.login_max_attempts) == timedelta(seconds=30)
    assert retry_delay(1000) == timedelta(seconds=settings.login_retry_delay_max_seconds)


def test_success_resets_counter(client: TestClient, registered_user, test_session):
    for _ in range(settings.login_max_attempts - 1):
        login(client, "wrongpassword")

    assert login(client, "testpassword").status_code == 200
    assert attempt_row(test_session) is None

    # Le compteur est reparti à zéro : cinq nouveaux essais libres.
    for _ in range(settings.login_max_attempts):
        assert login(client, "wrongpassword").status_code == 401


def test_counter_resets_after_inactivity(client: TestClient, registered_user, test_session):
    for _ in range(settings.login_max_attempts):
        login(client, "wrongpassword")

    move_back_in_time(test_session, timedelta(minutes=settings.login_attempts_reset_minutes))

    login(client, "wrongpassword")
    assert attempt_row(test_session).attempt_count == 1


# La limite s'applique aussi à une adresse sans compte : sinon, la réponse 429
# révélerait quelles adresses en ont un.
def test_unknown_email_is_limited_too(client: TestClient):
    for _ in range(settings.login_max_attempts):
        assert login(client, "x", email="unknown@example.com").status_code == 401

    assert login(client, "x", email="unknown@example.com").status_code == 429


# Une adresse ne bloque pas les autres, et la casse ne contourne pas la limite.
def test_limit_is_per_email_and_case_insensitive(client: TestClient, registered_user):
    for _ in range(settings.login_max_attempts):
        login(client, "wrongpassword", email="Test@Example.com")

    assert login(client, "wrongpassword").status_code == 429
    assert login(client, "x", email="other@example.com").status_code == 401


# Seule l'empreinte de l'adresse est conservée.
def test_email_is_not_stored_in_clear(client: TestClient, test_session):
    login(client, "x", email="unknown@example.com")

    row = attempt_row(test_session, "unknown@example.com")
    assert row is not None
    assert "unknown" not in row.email_hash


def test_purge_removes_inactive_counters(client: TestClient, test_session):
    login(client, "x", email="old@example.com")
    login(client, "x", email="recent@example.com")
    move_back_in_time(test_session, timedelta(days=2), email="old@example.com")

    deleted = LoginAttemptRepository(test_session).delete_inactive_before(
        datetime.now(timezone.utc) - timedelta(days=1)
    )

    assert deleted == 1
    assert attempt_row(test_session, "old@example.com") is None
    assert attempt_row(test_session, "recent@example.com") is not None
