import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from betterself.core.database import Base, create_db_engine, get_db
from betterself.core.email import get_email_sender
from betterself.models.catalog_models import CATALOG_SCHEMA, STAGING_SCHEMA, write_catalog
from betterself.main import app
from betterself.models.user_models import User

"""
Pendant les tests, nous utilisons une base de données PostgreSQL dédiée (betterself_test),
distincte de la base de développement. Tester sur le même moteur qu'en production évite
les différences de comportement (types, longueurs, contraintes) qu'on aurait avec SQLite.

Isolation : le schéma est créé une seule fois pour toute la session de tests. Chaque test
s'exécute ensuite dans une transaction annulée à la fin du test, ce qui le rend rapide et
garantit qu'aucune donnée ne fuit d'un test à l'autre. Les commit() effectués pendant un
test (par le code ou par le test lui-même) deviennent des SAVEPOINT à l'intérieur de cette
transaction, grâce à join_transaction_mode="create_savepoint".

Ces fixtures fournissent aussi un client de test pour effectuer des requêtes HTTP vers l'application.
"""

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://betterself:betterself@localhost:5432/betterself_test",
)


@pytest.fixture(scope="session")
def test_engine():
    engine = create_db_engine(TEST_DATABASE_URL)

    # Repart d'un schéma propre, même si une session précédente a été interrompue.
    # Le catalogue n'existe que dans les tests qui le demandent (fixture off_catalog).
    Base.metadata.drop_all(bind=engine)
    with engine.begin() as connection:
        for schema in (CATALOG_SCHEMA, STAGING_SCHEMA):
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def test_session(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()

    db = Session(
        bind=connection,
        autoflush=True,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield db
    finally:
        db.close()
        # Annule tout ce que le test a écrit dans la base.
        transaction.rollback()
        connection.close()


# Remplace l'envoi SMTP : les courriels sont conservés en mémoire pour que
# les tests puissent lire leur contenu (par exemple le lien de vérification).
class FakeEmailSender:
    def __init__(self):
        self.sent: list[dict[str, str | None]] = []

    def send(self, to: str, subject: str, body: str, html: str | None = None) -> None:
        self.sent.append({"to": to, "subject": subject, "body": body, "html": html})


@pytest.fixture
def email_sender():
    return FakeEmailSender()


@pytest.fixture
def client(test_session, email_sender):
    def override_get_db():
        try:
            yield test_session
        finally:
            pass

    # Remplace la dépendance de base de données de l'application par la session de test
    app.dependency_overrides[get_db] = override_get_db
    # Aucun courriel réel n'est envoyé pendant les tests
    app.dependency_overrides[get_email_sender] = lambda: email_sender

    # Crée un client de test pour l'application FastAPI avec la session de test
    with TestClient(app) as test_client:
        yield test_client

    # Réinitialise les overrides des dépendances de l'application après chaque test
    app.dependency_overrides.clear()


# (code, nom, marque, portion, kcal, protéines, glucides, lipides, popularité)
PRODUCTS = [
    ("0000000000017", "Petit écolier chocolat au lait", "LU", 25, 498, 6, 66, 23, 900),
    ("0000000000024", "Lait", "Natrel", 250, 60, 3.2, 4.8, 3.25, 1),
    ("0000000000031", "Lait 2 %", "Québon", 250, 50, 3.3, 4.8, 2, 50),
    ("0000000000048", "Laitue romaine", None, None, 17, 1.2, 3.3, 0.3, 700),
    ("0000000000055", "Crème glacée", "Coaticook", 66, 207.123, 3.5, 24, 11, 10),
    ("0000000000062", "Boisson au lait", "Natrel", 250, 70, 3, 9, 2, 80),
    ("0000000000079", "Poudre portion trop petite", None, 0.5, 350, 10, 70, 3, 0),
    ("0000000000086", "Poudre portion trop grande", None, 2500, 350, 10, 70, 3, 0),
    ("0000000000093", "Poudre portion limite", None, 1000, 350, 10, 70, 3, 0),
    ("0055653170259", "Biscuits à l'érable", "Dare", 20, 470.588, 5, 70, 19, 5),
    # Ponctuation à l'intérieur d'un mot : le mot doit quand même être trouvé.
    ("0000000000109", "Mr.Noodles poulet", "Nissin", 85, 450, 9, 60, 18, 3),
    ("0000000000116", "Jus pomme/mangue", "Oasis", 250, 45, 0.2, 11, 0, 4),
    ("0000000000123", "Yogourt 3.25 %", "Liberté", 175, 90, 4, 5, 3.25, 2),
]

# Unités tirées de `serving_size` : code → (unité, pluriel, poids, poids estimé).
PRODUCT_UNITS = {
    "0000000000017": ("biscuit", "biscuits", 12.5, 0),  # « 2 cookies (25 g) »
    "0000000000024": ("tasse", "tasses", 250, 1),        # « 1 cup (250 ml) »
    "0000000000031": (None, None, None, 1),              # « 250 ml »
}


# Tuples dans l'ordre de catalog_models.PRODUCT_COLUMNS.
def catalog_rows() -> list[tuple]:
    rows = []
    for code, name, brands, serving_g, kcal, protein, carbs, fat, scans in PRODUCTS:
        unit_name, unit_name_plural, unit_g, estimated = PRODUCT_UNITS.get(code, (None, None, None, 0))
        rows.append((
            code, name, brands, None, serving_g, unit_name, unit_name_plural, unit_g,
            bool(estimated), kcal, protein, carbs, fat, scans, None,
        ))
    return rows


# Construit le petit catalogue de test dans la transaction du test, avec la même
# fonction que build_catalog.py. Il disparaît avec l'annulation de la transaction.
@pytest.fixture
def off_catalog(test_session):
    write_catalog(test_session.connection(), catalog_rows())


# Retire le catalogue en cours de test, pour simuler un catalogue jamais construit.
@pytest.fixture
def remove_catalog(test_session):
    def remove():
        test_session.execute(text(f'DROP SCHEMA "{CATALOG_SCHEMA}" CASCADE'))
    return remove
