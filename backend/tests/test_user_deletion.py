from datetime import date

from sqlalchemy import func, select, text

from betterself.models.consumption_models import FoodConsumption
from betterself.models.food_models import Food
from betterself.models.measurement_models import Measurement
from betterself.models.recipe_models import Recipe
from betterself.models.user_models import User
from tests.api_helpers import CONSUMPTIONS_URL, MEASUREMENTS_URL, create_food, create_recipe
from tests.utils import TEST_USER_EMAIL, auth_headers, register_and_login

"""
Suppression d'un compte directement dans PostgreSQL (DELETE FROM users).
Les clés étrangères doivent emporter toutes les données personnelles de
l'utilisateur, sans qu'il faille vider les tables une à une.
"""


def count(session, model, **filters) -> int:
    return session.scalar(select(func.count()).select_from(model).filter_by(**filters))


def test_delete_user_removes_personal_data(client, test_session):
    headers = auth_headers(register_and_login(client))
    food = create_food(client, headers, name="Pomme")
    recipe = create_recipe(client, headers)

    # Une pesée, un aliment et une recette dans le journal.
    response = client.post(
        MEASUREMENTS_URL,
        json={"date": date.today().isoformat(), "weight_kg": 80},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    for payload in (
        {"food_id": food["id"], "quantity_g": 100, "meal_type": "breakfast"},
        {"recipe_id": recipe["id"], "quantity_g": 200, "meal_type": "lunch"},
    ):
        response = client.post(CONSUMPTIONS_URL, json=payload, headers=headers)
        assert response.status_code == 201, response.text

    user_id = test_session.scalar(select(User.id).where(User.email == TEST_USER_EMAIL))

    test_session.execute(text("DELETE FROM users WHERE id = :id"), {"id": user_id})
    test_session.expire_all()

    assert count(test_session, User, id=user_id) == 0
    assert count(test_session, Measurement, user_id=user_id) == 0
    assert count(test_session, FoodConsumption, user_id=user_id) == 0
    assert count(test_session, Recipe, user_id=user_id) == 0
    # Les aliments créés restent dans le catalogue partagé, sans auteur.
    assert test_session.get(Food, food["id"]).created_by_user_id is None
