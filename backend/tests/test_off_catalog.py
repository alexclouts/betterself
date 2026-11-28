from decimal import Decimal

import pytest
from sqlalchemy import func, select, text

from betterself.core.exceptions import CatalogUnavailable
from betterself.models.catalog_models import STAGING_SCHEMA, products, replace_catalog
from betterself.models.food_models import Food, FoodSource
from betterself.repos.off_catalog_repo import OffCatalogRepository
from betterself.scripts.refresh_food_units import refresh_food_units
from tests.api_helpers import FOODS_URL, RECIPES_URL
from tests.conftest import catalog_rows
from tests.test_food_search import names, search
from tests.utils import auth_headers, register_and_login, register_and_login_other_user

CATALOG_URL = f"{FOODS_URL}/catalog"

@pytest.fixture
def catalog(test_session, off_catalog):
    return OffCatalogRepository(test_session)


@pytest.fixture
def headers(client, off_catalog):
    return auth_headers(register_and_login(client))


# Recherche sans aliment dans la base : seuls les produits du catalogue répondent.
def search_catalog(client, headers, query, **params):
    return names(search(client, headers, query, **params))


# --- Recherche dans le catalogue ---


def test_search_prefers_exact_then_leading_word_then_popularity(client, headers):
    assert search_catalog(client, headers, "lait") == [
        "Lait",                            # nom exact
        "Lait 2 %",                        # commence par le mot entier
        "Petit écolier chocolat au lait",  # contient le mot entier, plus populaire
        "Boisson au lait",                 # contient le mot entier
        "Laitue romaine",                  # seulement un préfixe de mot
    ]


@pytest.mark.parametrize("query", ["creme glacee", "CRÈME GLACÉE", "crème gla"])
def test_search_ignores_accents_and_case(client, headers, query):
    assert search_catalog(client, headers, query) == ["Crème glacée"]


def test_search_matches_brand_and_name_together(client, headers):
    assert search_catalog(client, headers, "natrel boisson") == ["Boisson au lait"]


# La syntaxe tsquery saisie par l'utilisateur ne doit jamais être interprétée.
@pytest.mark.parametrize(
    "query",
    ['"', "lait\"", "lait OR creme", "lait & !creme", "lait:*", "(lait | creme)", "l'érable", "2 %", "-", "()", "   ", "", "\x00"],
)
def test_search_never_fails_on_special_characters(client, headers, query):
    assert isinstance(search(client, headers, query), list)


def test_search_treats_operators_as_words(client, headers):
    assert search_catalog(client, headers, "lait OR creme") == []


# Le point, la barre oblique et la décimale séparent les mots, comme dans les termes cherchés.
@pytest.mark.parametrize(
    ("query", "expected"),
    [("noodles", "Mr.Noodles poulet"), ("mr noodles", "Mr.Noodles poulet"),
     ("mangue", "Jus pomme/mangue"), ("yogourt 3.25", "Yogourt 3.25 %")],
)
def test_search_splits_words_on_punctuation(client, headers, query, expected):
    assert search_catalog(client, headers, query) == [expected]


def test_search_handles_apostrophes(client, headers):
    assert search_catalog(client, headers, "l'erable") == ["Biscuits à l'érable"]


def test_search_respects_limit(client, headers):
    assert len(search(client, headers, "lait", limit=2)) == 2


# Un code-barres UPC (12 chiffres) correspond au code EAN-13 du catalogue.
@pytest.mark.parametrize("query", ["0055653170259", "055653170259", "55653170259"])
def test_search_by_barcode(client, headers, query):
    assert search_catalog(client, headers, query) == ["Biscuits à l'érable"]


def test_get_by_code(catalog):
    product = catalog.get("0000000000031")
    assert product.name == "Lait 2 %"
    assert product.serving_g == 250
    assert catalog.get("9999999999999") is None


# Un catalogue jamais construit ne doit pas être confondu avec une recherche sans résultat.
def test_missing_catalog_is_unavailable(test_session):
    catalog = OffCatalogRepository(test_session)
    assert catalog.is_available() is False
    with pytest.raises(CatalogUnavailable):
        catalog.get("0000000000024")
    with pytest.raises(CatalogUnavailable):
        catalog.get_many(["0000000000024"])


# Un catalogue que l'application n'a pas le droit de lire est indisponible, sans erreur SQL
# qui annulerait la transaction. Arrive si le schéma est recréé sans accorder les droits.
def test_catalog_without_privileges_is_unavailable(test_session, catalog):
    role = "betterself_lecteur_test"

    def available_as_role() -> bool:
        test_session.execute(text(f"SET LOCAL ROLE {role}"))
        try:
            return catalog.is_available()
        finally:
            test_session.execute(text("RESET ROLE"))

    test_session.execute(text(f"CREATE ROLE {role}"))
    assert available_as_role() is False

    test_session.execute(text(f"GRANT USAGE ON SCHEMA catalog TO {role}"))
    assert available_as_role() is False

    test_session.execute(text(f"GRANT SELECT ON catalog.products TO {role}"))
    assert available_as_role() is True
    # La transaction est toujours utilisable.
    assert catalog.get("0000000000024").name == "Lait"


# Un seul paramètre SQL, peu importe le nombre de codes (PostgreSQL en accepte 65 535).
def test_get_many_accepts_many_codes(catalog):
    codes = [f"{number:013d}" for number in range(70_000)]
    found = catalog.get_many(codes)
    assert found["0000000000024"].name == "Lait"
    assert len(found) == 12


# --- Mise à jour du catalogue ---


def count_products(test_session) -> int:
    return test_session.scalar(select(func.count()).select_from(products))


# Le nouveau catalogue remplace l'ancien en entier, et le schéma temporaire disparaît.
def test_replace_catalog_swaps_contents(test_session, catalog):
    assert count_products(test_session) == len(catalog_rows())

    replace_catalog(test_session.connection(), catalog_rows()[:2])

    assert count_products(test_session) == 2
    assert catalog.get("0000000000017").name == "Petit écolier chocolat au lait"
    assert catalog.get("0000000000055") is None
    staging = test_session.scalar(select(func.to_regnamespace(STAGING_SCHEMA)))
    assert staging is None


# Le premier catalogue peut être construit dans une base qui n'en a pas encore.
def test_replace_catalog_creates_first_catalog(test_session):
    replace_catalog(test_session.connection(), catalog_rows())
    assert OffCatalogRepository(test_session).get("0000000000024").name == "Lait"


# --- Routes ---


def test_import_without_catalog(client):
    headers = auth_headers(register_and_login(client))
    response = client.post(f"{CATALOG_URL}/0000000000024/import", headers=headers)
    assert response.status_code == 503


def test_import_creates_food(client, off_catalog):
    token = register_and_login(client)
    response = client.post(
        f"{CATALOG_URL}/0000000000055/import", headers=auth_headers(token)
    )
    assert response.status_code == 201
    food = response.json()
    assert food["name"] == "Crème glacée"
    assert food["brand"] == "Coaticook"
    assert food["source"] == "open_food_facts"
    assert food["external_reference_id"] == "0000000000055"
    assert food["created_by_user_id"] is None
    assert Decimal(food["reference_weight_g"]) == 100
    assert Decimal(food["calories_kcal"]) == Decimal("207.12")
    assert client.get(f"{FOODS_URL}/{food['id']}").status_code == 200


# Deux utilisateurs qui choisissent le même produit partagent le même aliment.
def test_import_is_idempotent(client, off_catalog, test_session):
    first = client.post(
        f"{CATALOG_URL}/0000000000024/import",
        headers=auth_headers(register_and_login(client)),
    )
    second = client.post(
        f"{CATALOG_URL}/0000000000024/import",
        headers=auth_headers(register_and_login_other_user(client)),
    )
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json()["id"] == second.json()["id"]
    assert test_session.scalar(select(func.count()).select_from(Food)) == 1


# Un produit retiré du catalogue reste utilisable s'il a déjà été importé.
def test_import_returns_existing_food_without_catalog(client, off_catalog, remove_catalog):
    headers = auth_headers(register_and_login(client))
    url = f"{CATALOG_URL}/0000000000024/import"
    first = client.post(url, headers=headers)
    remove_catalog()
    second = client.post(url, headers=headers)
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]


# La portion du fabricant est conservée avec l'aliment.
def test_import_keeps_serving(client, off_catalog):
    headers = auth_headers(register_and_login(client))
    food = client.post(f"{CATALOG_URL}/0000000000024/import", headers=headers).json()
    assert Decimal(food["serving_g"]) == 250
    # Les valeurs nutritives restent exprimées pour 100 g.
    assert Decimal(food["reference_weight_g"]) == 100

    # Elle est aussi retournée par la lecture et par la recherche.
    read = client.get(f"{FOODS_URL}/{food['id']}").json()
    (found,) = client.get(FOODS_URL, params={"query": "lait"}).json()
    assert Decimal(read["serving_g"]) == Decimal(found["serving_g"]) == 250


def test_import_without_serving(client, off_catalog):
    headers = auth_headers(register_and_login(client))
    food = client.post(f"{CATALOG_URL}/0000000000048/import", headers=headers).json()
    assert food["serving_g"] is None


# Les données participatives contiennent des portions invraisemblables.
@pytest.mark.parametrize(
    ("code", "expected"),
    [("0000000000079", None), ("0000000000086", None), ("0000000000093", 1000), ("0000000000055", 66)],
)
def test_implausible_servings_are_ignored(catalog, code, expected):
    assert catalog.get(code).serving_g == expected


# --- Unités ---


def test_get_reads_unit(catalog):
    product = catalog.get("0000000000017")
    assert (product.unit_name, product.unit_name_plural, product.unit_g) == ("biscuit", "biscuits", 12.5)
    assert product.weight_is_estimated is False


def test_product_without_unit(catalog):
    product = catalog.get("0000000000048")
    assert (product.unit_name, product.unit_name_plural, product.unit_g) == (None, None, None)
    assert product.weight_is_estimated is False


# Une portion en volume (« 250 ml ») est estimée même sans unité.
def test_volume_serving_is_estimated(catalog):
    product = catalog.get("0000000000031")
    assert product.unit_name is None
    assert product.weight_is_estimated is True


def test_import_keeps_unit(client, off_catalog):
    headers = auth_headers(register_and_login(client))
    food = client.post(f"{CATALOG_URL}/0000000000024/import", headers=headers).json()
    assert (food["unit_name"], food["unit_name_plural"]) == ("tasse", "tasses")
    assert Decimal(food["unit_g"]) == 250
    assert food["weight_is_estimated"] is True

    # Elle est aussi retournée par la lecture et par la recherche.
    read = client.get(f"{FOODS_URL}/{food['id']}").json()
    (found,) = client.get(FOODS_URL, params={"query": "lait"}).json()
    assert read["unit_name"] == found["unit_name"] == "tasse"
    assert read["weight_is_estimated"] is found["weight_is_estimated"] is True


# Le résultat de recherche d'un produit pas encore importé porte aussi l'unité.
def test_search_result_has_unit(client, off_catalog):
    headers = auth_headers(register_and_login(client))
    results = client.get(f"{FOODS_URL}/search", params={"query": "ecolier"}, headers=headers).json()
    result = results["results"][0]
    assert result["catalog_code"] == "0000000000017"
    assert (result["unit_name"], Decimal(result["unit_g"])) == ("biscuit", Decimal("12.5"))
    assert result["weight_is_estimated"] is False


def test_import_unknown_product(client, off_catalog):
    response = client.post(
        f"{CATALOG_URL}/9999999999999/import",
        headers=auth_headers(register_and_login(client)),
    )
    assert response.status_code == 404


def test_import_requires_authentication(client, off_catalog):
    assert client.post(f"{CATALOG_URL}/0000000000024/import").status_code == 401


# Un aliment manuel portant le même code ne doit pas être confondu avec le produit.
def test_import_ignores_manual_food_with_same_reference(client, off_catalog):
    headers = auth_headers(register_and_login(client))
    manual = client.post(
        FOODS_URL,
        headers=headers,
        json={
            "name": "Mon lait", "reference_weight_g": 100, "calories_kcal": 60,
            "protein_g": 3, "carbohydrates_g": 5, "fat_g": 3,
            "external_reference_id": "0000000000024",
        },
    )
    assert manual.status_code == 201
    response = client.post(f"{CATALOG_URL}/0000000000024/import", headers=headers)
    assert response.status_code == 201
    assert response.json()["id"] != manual.json()["id"]


# Deux imports simultanés : la contrainte unique tranche, sans erreur 500.
def test_import_survives_concurrent_insert(test_session, catalog, monkeypatch):
    from betterself.repos.food_repo import FoodRepository

    repository = FoodRepository(test_session)
    product = catalog.get("0000000000024")
    existing, created = repository.get_or_import_product(product)
    assert created is True

    # Simule une vérification initiale faite juste avant l'insertion concurrente.
    real_lookup = repository.get_by_external_reference
    calls = []

    def stale_lookup(code):
        calls.append(code)
        return None if len(calls) == 1 else real_lookup(code)

    monkeypatch.setattr(repository, "get_by_external_reference", stale_lookup)
    food, created = repository.get_or_import_product(product)
    assert created is False
    assert food.id == existing.id
    assert food.source is FoodSource.OPEN_FOOD_FACTS


# L'aliment importé s'utilise dans le journal comme les autres.
def test_imported_food_can_be_consumed(client, off_catalog):
    headers = auth_headers(register_and_login(client))
    food = client.post(f"{CATALOG_URL}/0000000000024/import", headers=headers).json()
    response = client.post(
        "/food-consumptions",
        headers=headers,
        json={"food_id": food["id"], "quantity_g": 250, "meal_type": "breakfast"},
    )
    assert response.status_code == 201
    assert Decimal(response.json()["calories_kcal"]) == 150


# L'ingrédient d'une recette garde l'unité de l'aliment importé.
def test_recipe_ingredient_has_unit(client, off_catalog):
    headers = auth_headers(register_and_login(client))
    food = client.post(f"{CATALOG_URL}/0000000000017/import", headers=headers).json()
    recipe = client.post(
        RECIPES_URL,
        json={"name": "Collation", "servings": 1, "ingredients": [{"food_id": food["id"], "quantity_g": 25}]},
        headers=headers,
    ).json()
    ingredient_food = recipe["ingredients"][0]["food"]
    assert (ingredient_food["unit_name"], Decimal(ingredient_food["unit_g"])) == ("biscuit", Decimal("12.5"))
    assert ingredient_food["weight_is_estimated"] is False


# --- Rattrapage des unités des aliments déjà importés ---


def imported_food(test_session, code, **values):
    food = Food(
        name="Ancien import", reference_weight_g=Decimal("100"), calories_kcal=Decimal("60"),
        protein_g=Decimal("3"), carbohydrates_g=Decimal("5"), fat_g=Decimal("3"),
        source=FoodSource.OPEN_FOOD_FACTS, external_reference_id=code, **values,
    )
    test_session.add(food)
    test_session.flush()
    return food


def test_refresh_copies_catalog_units(test_session, catalog):
    old = imported_food(test_session, "0000000000024")                 # sans unité → tasse
    current = imported_food(                                           # déjà à jour
        test_session, "0000000000017",
        unit_name="biscuit", unit_name_plural="biscuits", unit_g=Decimal("12.5"),
    )
    gone = imported_food(test_session, "9999999999999")                # absent du catalogue
    manual = Food(
        name="Maison", reference_weight_g=Decimal("100"), calories_kcal=Decimal("60"),
        protein_g=Decimal("3"), carbohydrates_g=Decimal("5"), fat_g=Decimal("3"),
    )
    test_session.add(manual)

    report = refresh_food_units(test_session, catalog)

    assert (report.updated, report.unchanged, report.missing) == (1, 1, 1)
    assert (old.unit_name, old.unit_name_plural, old.unit_g, old.weight_is_estimated) == (
        "tasse", "tasses", Decimal("250"), True,
    )
    assert current.unit_name == "biscuit"
    assert gone.unit_name is None and manual.unit_name is None
