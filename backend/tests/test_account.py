from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import func, select, update

from betterself.core.config import settings
from betterself.core.terms import TERMS_VERSION
from betterself.models.consumption_models import FoodConsumption
from betterself.models.food_models import Food
from betterself.models.measurement_models import Measurement
from betterself.models.recipe_models import Recipe
from betterself.models.refresh_token_models import RefreshToken
from betterself.models.user_models import User
from tests.api_helpers import (
    CONSUMPTIONS_URL,
    MEASUREMENTS_URL,
    USERS_URL,
    create_food,
    create_recipe,
)
from tests.utils import (
    OTHER_USER_EMAIL,
    TEST_USER_EMAIL,
    TEST_USER_PASSWORD,
    auth_headers,
    register_and_login,
    register_and_login_other_user,
)

"""
Droits de la personne sur son compte (politique de confidentialité, « Vos droits ») :
copie des renseignements, suppression du compte, acceptation d'une nouvelle version
des conditions. Aussi : un compte suspendu (is_active faux) ne peut plus s'en servir.
"""

ME_URL = f"{USERS_URL}/me"


def count(session, model, **filters) -> int:
    return session.scalar(select(func.count()).select_from(model).filter_by(**filters))


def user_id(session, email: str = TEST_USER_EMAIL):
    return session.scalar(select(User.id).where(User.email == email))


# Un compte avec une pesée, un aliment créé, une recette et deux entrées au journal.
def account_with_data(client) -> tuple[dict, dict, dict]:
    headers = auth_headers(register_and_login(client))
    food = create_food(client, headers, name="Pomme")
    recipe = create_recipe(client, headers)

    response = client.post(
        MEASUREMENTS_URL,
        json={"date": date.today().isoformat(), "weight_kg": 80},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    for payload in (
        {"food_id": food["id"], "quantity_g": 100, "meal_type": "breakfast", "notes": "Collation"},
        {"recipe_id": recipe["id"], "quantity_g": 200, "meal_type": "lunch"},
    ):
        response = client.post(CONSUMPTIONS_URL, json=payload, headers=headers)
        assert response.status_code == 201, response.text
    return headers, food, recipe


# --- Copie des renseignements -------------------------------------------------------


def test_export_contains_personal_data(client: TestClient):
    headers, food, recipe = account_with_data(client)

    response = client.get(f"{ME_URL}/export", headers=headers)

    assert response.status_code == 200, response.text
    assert "attachment" in response.headers["content-disposition"]
    assert response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["account"]["email"] == TEST_USER_EMAIL
    assert data["account"]["terms_version"] == TERMS_VERSION
    assert [m["weight_kg"] for m in data["measurements"]] == [80]
    assert len(data["food_consumptions"]) == 2
    assert data["food_consumptions"][0]["notes"] == "Collation"
    assert [r["id"] for r in data["recipes"]] == [recipe["id"]]
    assert data["recipes"][0]["ingredients"][0]["food_name"] == "Riz brun cuit"
    assert {f["id"] for f in data["created_foods"]} >= {food["id"]}


# Les empreintes du mot de passe et des jetons ne font pas partie de la copie.
def test_export_excludes_secrets(client: TestClient):
    headers, _, _ = account_with_data(client)

    body = client.get(f"{ME_URL}/export", headers=headers).text

    assert "pwd_hash" not in body
    assert "token_hash" not in body
    assert "$argon2" not in body


# Chaque personne n'obtient que ses propres renseignements.
def test_export_is_limited_to_current_user(client: TestClient):
    account_with_data(client)
    other_headers = auth_headers(register_and_login_other_user(client))

    data = client.get(f"{ME_URL}/export", headers=other_headers).json()

    assert data["account"]["email"] == OTHER_USER_EMAIL
    assert data["profile"] is None
    assert data["measurements"] == []
    assert data["food_consumptions"] == []
    assert data["recipes"] == []
    assert data["created_foods"] == []


def test_export_requires_authentication(client: TestClient):
    assert client.get(f"{ME_URL}/export").status_code == 401


# --- Suppression du compte -----------------------------------------------------------


def test_delete_account_removes_personal_data(client: TestClient, test_session):
    headers, food, _ = account_with_data(client)
    uid = user_id(test_session)

    response = client.request("DELETE", ME_URL, json={"password": TEST_USER_PASSWORD}, headers=headers)

    assert response.status_code == 204, response.text
    # Le cookie de rafraîchissement de l'appareil est effacé.
    assert f"{settings.refresh_cookie_name}=" in response.headers.get("set-cookie", "")
    test_session.expire_all()
    assert count(test_session, User, id=uid) == 0
    assert count(test_session, Measurement, user_id=uid) == 0
    assert count(test_session, FoodConsumption, user_id=uid) == 0
    assert count(test_session, Recipe, user_id=uid) == 0
    assert count(test_session, RefreshToken, user_id=uid) == 0
    # L'aliment créé reste dans la liste commune, sans lien avec la personne.
    assert test_session.get(Food, food["id"]).created_by_user_id is None


def test_deleted_account_cannot_be_used(client: TestClient):
    headers, _, _ = account_with_data(client)
    client.request("DELETE", ME_URL, json={"password": TEST_USER_PASSWORD}, headers=headers)

    # Le jeton d'accès encore valide ne donne plus accès à rien.
    assert client.get(ME_URL, headers=headers).status_code == 401
    response = client.post("/auth/login", data={"username": TEST_USER_EMAIL, "password": TEST_USER_PASSWORD})
    assert response.status_code == 401


def test_delete_account_with_wrong_password_is_refused(client: TestClient, test_session):
    headers, _, _ = account_with_data(client)

    response = client.request("DELETE", ME_URL, json={"password": "mauvais-mot-de-passe"}, headers=headers)

    # 403 (et non 401) : le frontend ne doit pas croire la session expirée.
    assert response.status_code == 403
    assert response.json()["detail"] == "Le mot de passe est incorrect."
    test_session.expire_all()
    assert count(test_session, User, email=TEST_USER_EMAIL) == 1


def test_delete_account_requires_password(client: TestClient):
    headers, _, _ = account_with_data(client)

    assert client.request("DELETE", ME_URL, json={}, headers=headers).status_code == 422


def test_delete_account_keeps_other_users(client: TestClient, test_session):
    headers, _, _ = account_with_data(client)
    register_and_login_other_user(client)

    client.request("DELETE", ME_URL, json={"password": TEST_USER_PASSWORD}, headers=headers)

    test_session.expire_all()
    assert count(test_session, User, email=OTHER_USER_EMAIL) == 1


# --- Nouvelle version des conditions ---------------------------------------------------


def test_current_user_reports_terms_status(client: TestClient):
    headers = auth_headers(register_and_login(client))

    data = client.get(ME_URL, headers=headers).json()

    assert data["terms_version"] == TERMS_VERSION
    assert data["terms_accepted_at"] is not None
    assert data["terms_up_to_date"] is True


# Compte créé avec une ancienne version (ou avant les conditions) : il doit accepter
# la version en vigueur, puis terms_up_to_date redevient vrai.
def test_accept_new_terms_version(client: TestClient, test_session):
    headers = auth_headers(register_and_login(client))
    test_session.execute(
        update(User).where(User.email == TEST_USER_EMAIL).values(terms_version=None, terms_accepted_at=None)
    )

    assert client.get(ME_URL, headers=headers).json()["terms_up_to_date"] is False

    response = client.post(
        f"{ME_URL}/terms",
        json={"terms_accepted": True, "terms_version": TERMS_VERSION},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    assert response.json()["terms_up_to_date"] is True
    assert response.json()["terms_accepted_at"] is not None


def test_accept_terms_refuses_unchecked_or_outdated(client: TestClient):
    headers = auth_headers(register_and_login(client))

    for payload in (
        {"terms_accepted": False, "terms_version": TERMS_VERSION},
        {"terms_accepted": True, "terms_version": "0.1"},
    ):
        response = client.post(f"{ME_URL}/terms", json=payload, headers=headers)
        assert response.status_code == 422


# --- Compte suspendu --------------------------------------------------------------------


def suspend(session, email: str = TEST_USER_EMAIL) -> None:
    session.execute(update(User).where(User.email == email).values(is_active=False))
    session.expire_all()


def test_suspended_account_cannot_log_in(client: TestClient, test_session):
    register_and_login(client)
    suspend(test_session)

    response = client.post("/auth/login", data={"username": TEST_USER_EMAIL, "password": TEST_USER_PASSWORD})

    assert response.status_code == 423
    assert "suspendu" in response.json()["detail"]


# Sans le bon mot de passe, la réponse ne révèle pas que le compte est suspendu.
def test_suspended_account_wrong_password_reveals_nothing(client: TestClient, test_session):
    register_and_login(client)
    suspend(test_session)

    response = client.post("/auth/login", data={"username": TEST_USER_EMAIL, "password": "mauvais"})

    assert response.status_code == 401


def test_suspended_account_access_token_is_refused(client: TestClient, test_session):
    headers = auth_headers(register_and_login(client))
    suspend(test_session)

    assert client.get(ME_URL, headers=headers).status_code == 401
    assert client.get("/food-consumptions/summary", headers=headers).status_code == 401
