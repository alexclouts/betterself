from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from tests.api_helpers import ONBOARDING_URL, NUTRITION_GOAL_URL, PROFILE_URL, TARGET_URL
from tests.utils import auth_headers, register_and_login

# Retourne le payload pour la création d'un onboarding
def make_onboarding_create_payload(
    *,
    goal_type: str = "lose_weight",
    pace: str | None = "moderate",
    current_weight_kg: float = 80.0,
    target_weight_kg: float | None = 70.0,
) -> dict:
    return {
        "goal_type": goal_type,
        "pace": pace,
        "first_name": "Test User",
        "birth_year": 2000,
        "sex": "male",
        "height_cm": 180,
        "current_weight_kg": current_weight_kg,
        "target_weight_kg": target_weight_kg,
        "activity_level": "moderately_active",
    }


# Teste la prévisualisation de l'objectif de perte de poids et vérifie le timeline estimé.
def test_preview_goal_weight_loss_returns_timeline(
    client: TestClient,
) -> None:
    payload = make_onboarding_create_payload(
        goal_type="lose_weight",
        pace="moderate",
        current_weight_kg=80.0,
        target_weight_kg=70.0,
    )
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )
    assert response.status_code == 200

    data = response.json()
    assert data["goal_type"] == "lose_weight"
    assert data["pace"] == "moderate"
    assert Decimal(str(data["current_weight_kg"])) == Decimal("80.0")
    assert Decimal(str(data["target_weight_kg"])) == Decimal("70.0")
    assert Decimal(str(data["estimated_weeks"])) == Decimal("22.0")
    assert date.fromisoformat(data["estimated_completion_date"]) == (date.today() + timedelta(days=154))
    assert int(data["first_target_calories_kcal"]) > 0


# Vérifie l'ajustement positif des calories pour l'objectif de gain musculaire
def test_preview_goal_muscle_gain_returns_positive_adjustment(client: TestClient) -> None:
    payload = make_onboarding_create_payload(
        goal_type="gain_muscle",
        pace="moderate",
        current_weight_kg=70.0,
        target_weight_kg=80.0,
    )
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload
    )
    print(response.json())
    assert response.status_code == 200

    data = response.json()
    assert data["goal_type"] == "gain_muscle"
    assert data["pace"] == "moderate"
    assert Decimal(str(data["current_weight_kg"])) == Decimal("70.0")
    assert Decimal(str(data["target_weight_kg"])) == Decimal("80.0")

    assert Decimal(str(data["estimated_weeks"])) == Decimal("22.0")
    assert int(data["first_target_calories_kcal"]) > 1200


# Vérifie que l'objectif de maintien n'a pas de timeline estimée et que les calories cibles sont correctes.
def test_preview_goal_maintenance_has_no_timeline(client: TestClient) -> None:
    payload = make_onboarding_create_payload(
        goal_type="maintain_weight",
        pace=None,
        current_weight_kg=80.0,
        target_weight_kg=None,
    )

    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )
    assert response.status_code == 200

    data = response.json()
    assert data["goal_type"] == "maintain_weight"
    assert data["pace"] is None
    assert data["estimated_weeks"] is None
    assert data["estimated_completion_date"] is None
    assert int(data["first_target_calories_kcal"]) > 1200


# Vérifie que la prévisualisation de l'objectif ne crée pas de profil utilisateur.
def test_preview_goal_does_not_create_profile(
    client: TestClient
) -> None:
    access_token = register_and_login(client)
    payload = make_onboarding_create_payload()

    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
        headers=auth_headers(access_token),
    )
    assert response.status_code == 200
    # Vérifier que le profile n'a pas été créé
    response = client.get(
        PROFILE_URL,
        headers=auth_headers(access_token)
    )
    assert response.status_code == 404




# Vérifie que la prévisualisation de l'objectif ne crée pas d'objectif nutritionnel.
def test_preview_goal_does_not_create_nutrition_goal(client: TestClient) -> None:
    access_token = register_and_login(client)
    payload = make_onboarding_create_payload()

    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
        headers=auth_headers(access_token)
    )
    assert response.status_code == 200
    # Vérifier que le nutrition goal n'a pas été créé
    goal = client.get(
        f"{NUTRITION_GOAL_URL}/current",
        headers=auth_headers(access_token)
    )
    assert goal.status_code == 404


# Vérifie que la prévisualisation de l'objectif ne crée pas de cible nutritionnelle.
def test_preview_goal_does_not_create_goal_target(
    client: TestClient,
) -> None:
    access_token = register_and_login(client)
    payload = make_onboarding_create_payload()

    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
        headers=auth_headers(access_token),
    )
    assert response.status_code == 200

    # Vérifier que le goal target n'a pas été créé
    response = client.get(
        TARGET_URL,
        headers=auth_headers(access_token)
    )
    assert response.status_code == 404


# Un objectif de perte de poids doit avoir un rythme défini.
def test_preview_goal_rejects_missing_pace_for_weight_loss(
    client: TestClient
) -> None:
    payload = make_onboarding_create_payload(
        goal_type="lose_weight",
        pace=None,
    )
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )
    assert response.status_code == 422

    data = response.json()
    assert "pace" in str(data)


# Un objectif de gain musculaire doit avoir un rythme défini.
def test_preview_goal_rejects_missing_pace_for_muscle_gain(
    client: TestClient
) -> None:
    payload = make_onboarding_create_payload(
        goal_type="gain_muscle",
        pace=None,
    )
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )
    assert response.status_code == 422

    data = response.json()
    assert "pace" in str(data)


# Un objectif de perte de poids ne peut pas avoir un poids cible égal au poids actuel.
def test_preview_goal_rejects_target_equal_to_current_for_weight_loss(client: TestClient) -> None:
    payload = make_onboarding_create_payload(
        goal_type="lose_weight",
        pace="moderate",
        current_weight_kg=80.0,
        target_weight_kg=80.0,
    )
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )
    assert response.status_code == 422


# Un objectif de perte de poids ne peut pas avoir un poids cible supérieur au poids actuel.
def test_preview_goal_rejects_target_above_current_for_weight_loss(client: TestClient) -> None:
    payload = make_onboarding_create_payload(
        goal_type="lose_weight",
        pace="moderate",
        current_weight_kg=80.0,
        target_weight_kg=90.0,
    )
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )
    assert response.status_code == 422


# Un objectif de gain musculaire ne peut pas avoir un poids cible inférieur au poids actuel.
def test_preview_goal_rejects_target_below_current_for_muscle_gain(client: TestClient) -> None:
    payload = make_onboarding_create_payload(
        goal_type="gain_muscle",
        pace="moderate",
        current_weight_kg=80.0,
        target_weight_kg=70.0,
    )
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )
    assert response.status_code == 422


# Un objectif de maintien ne doit pas avoir de rythme défini.
def test_preview_goal_rejects_pace_for_maintenance(client: TestClient) -> None:
    payload = make_onboarding_create_payload(
        goal_type="maintain_weight",
        pace="moderate",
        current_weight_kg=80.0,
        target_weight_kg=80.0,
    )

    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )

    assert response.status_code == 422


# Un objectif de perte de poids doit avoir un poids actuel valide.
def test_preview_goal_rejects_invalid_current_weight(client: TestClient) -> None:
    payload = make_onboarding_create_payload(
        current_weight_kg=20.0,
    )
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )
    assert response.status_code == 422


# Un objectif de perte de poids doit avoir un poids cible valide.
def test_preview_goal_rejects_invalid_target_weight(client: TestClient) -> None:
    payload = make_onboarding_create_payload(
        target_weight_kg=400.0,
    )
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=payload,
    )
    assert response.status_code == 422

# Profil dont la cible calorique tombe sous 1200 kcal avec un rythme agressif :
# BMR ≈ 1009 kcal, maintien ≈ 1211 kcal, cible ≈ 463 kcal.
def make_low_calorie_onboarding_payload() -> dict:
    payload = make_onboarding_create_payload(
        goal_type="lose_weight",
        pace="aggressive",
        current_weight_kg=50.0,
        target_weight_kg=45.0,
    )
    payload.update(
        {
            "sex": "female",
            "birth_year": date.today().year - 66,
            "height_cm": 160,
            "activity_level": "sedentary",
        }
    )
    return payload


# Vérifie que la prévisualisation refuse une cible calorique sous le minimum.
def test_preview_goal_rejects_target_below_minimum_calories(client: TestClient) -> None:
    response = client.post(
        f"{ONBOARDING_URL}/preview",
        json=make_low_calorie_onboarding_payload(),
    )
    assert response.status_code == 400, response.text
    assert "1200" in response.json()["detail"]


# Vérifie que l'onboarding est refusé (400, pas 500) et que rien n'est enregistré.
def test_complete_onboarding_rejects_target_below_minimum_calories(client: TestClient) -> None:
    access_token = register_and_login(client)
    headers = auth_headers(access_token)

    response = client.post(
        ONBOARDING_URL,
        json=make_low_calorie_onboarding_payload(),
        headers=headers,
    )
    assert response.status_code == 400, response.text
    assert "1200" in response.json()["detail"]

    status_response = client.get(f"{ONBOARDING_URL}/status", headers=headers)
    assert status_response.status_code == 200
    assert status_response.json()["is_complete"] is False


# Refaire l'onboarding ferme la cible active précédente au lieu de violer
# l'index unique « une seule cible active par utilisateur ».
def test_complete_onboarding_twice_keeps_single_active_target(client: TestClient) -> None:
    access_token = register_and_login(client)
    headers = auth_headers(access_token)

    first = client.post(ONBOARDING_URL, json=make_onboarding_create_payload(), headers=headers)
    assert first.status_code == 201, first.text

    second = client.post(
        ONBOARDING_URL,
        json=make_onboarding_create_payload(current_weight_kg=78.0, target_weight_kg=70.0),
        headers=headers,
    )
    assert second.status_code == 201, second.text

    current = client.get(TARGET_URL, headers=headers)
    assert current.status_code == 200, current.text
    assert Decimal(str(current.json()["reference_weight_kg"])) == Decimal("78")


# Âge minimal de 14 ans, comme pour le profil : la limite est acceptée, l'année suivante refusée.
def test_onboarding_minimum_age_boundary(client: TestClient) -> None:
    access_token = register_and_login(client)
    payload = make_onboarding_create_payload()

    payload["birth_year"] = date.today().year - 13
    response = client.post(ONBOARDING_URL, json=payload, headers=auth_headers(access_token))
    assert response.status_code == 422
    assert "14 ans" in response.text

    payload["birth_year"] = date.today().year - 14
    response = client.post(ONBOARDING_URL, json=payload, headers=auth_headers(access_token))
    assert response.status_code == 201


# L'onboarding enregistre les unités choisies dans le profil.
def test_complete_onboarding_saves_unit_preferences(client: TestClient) -> None:
    access_token = register_and_login(client)
    payload = make_onboarding_create_payload()
    payload["weight_unit"] = "lbs"
    payload["height_unit"] = "ft_in"

    response = client.post(ONBOARDING_URL, json=payload, headers=auth_headers(access_token))
    assert response.status_code == 201

    profile = client.get(PROFILE_URL, headers=auth_headers(access_token)).json()
    assert profile["weight_unit"] == "lbs"
    assert profile["height_unit"] == "ft_in"


# Sans unités dans la requête, le profil reçoit kg et cm.
def test_complete_onboarding_defaults_to_metric_units(client: TestClient) -> None:
    access_token = register_and_login(client)

    response = client.post(
        ONBOARDING_URL,
        json=make_onboarding_create_payload(),
        headers=auth_headers(access_token),
    )
    assert response.status_code == 201

    profile = client.get(PROFILE_URL, headers=auth_headers(access_token)).json()
    assert profile["weight_unit"] == "kg"
    assert profile["height_unit"] == "cm"


# Une unité inconnue est refusée.
def test_onboarding_rejects_unknown_unit(client: TestClient) -> None:
    payload = make_onboarding_create_payload()
    payload["weight_unit"] = "stone"

    response = client.post(f"{ONBOARDING_URL}/preview", json=payload)
    assert response.status_code == 422


# Modifier le profil sans unités conserve la préférence ; les fournir la change.
def test_profile_update_keeps_or_changes_unit_preferences(client: TestClient) -> None:
    access_token = register_and_login(client)
    payload = make_onboarding_create_payload()
    payload["weight_unit"] = "lbs"
    client.post(ONBOARDING_URL, json=payload, headers=auth_headers(access_token))

    profile_update = {
        "first_name": "Test",
        "year_of_birth": 2000,
        "sex": "male",
        "height_cm": 180,
        "activity_level": "moderately_active",
    }
    response = client.put(PROFILE_URL, json=profile_update, headers=auth_headers(access_token))
    assert response.status_code == 200
    assert response.json()["weight_unit"] == "lbs"

    response = client.put(
        PROFILE_URL,
        json={**profile_update, "weight_unit": "kg", "height_unit": "ft_in"},
        headers=auth_headers(access_token),
    )
    assert response.status_code == 200
    assert response.json()["weight_unit"] == "kg"
    assert response.json()["height_unit"] == "ft_in"
