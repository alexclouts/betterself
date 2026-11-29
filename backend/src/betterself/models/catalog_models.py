from collections.abc import Iterable

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Computed,
    Connection,
    Double,
    Index,
    Integer,
    MetaData,
    Table,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, TSVECTOR

from betterself.core.text_search import tokenize

"""
Catalogue Open Food Facts, dans le schéma PostgreSQL « catalog ».

Le catalogue ne fait pas partie des modèles de l'application (Base.metadata) :
Alembic ne le gère pas, puisque son contenu est remplacé en entier à chaque mise
à jour. Le script build_catalog le construit dans un schéma temporaire, puis
remplace l'ancien dans la même transaction (replace_catalog). Une recherche en
cours voit donc l'ancien catalogue ou le nouveau, jamais un catalogue à moitié chargé.

Les aliments choisis par les utilisateurs sont copiés dans la table `foods`
(FoodRepository.get_or_import_product) : ils ne dépendent pas du catalogue.
"""

CATALOG_SCHEMA = "catalog"
STAGING_SCHEMA = "catalog_new"

catalog_metadata = MetaData(schema=CATALOG_SCHEMA)

products = Table(
    "products",
    catalog_metadata,
    Column("code", Text, primary_key=True),
    Column("name", Text, nullable=False),
    Column("brands", Text),
    Column("categories_tags", Text),
    Column("serving_g", Double),
    Column("unit_name", Text),
    Column("unit_name_plural", Text),
    Column("unit_g", Double),
    Column("weight_is_estimated", Boolean, nullable=False),
    # Valeurs nutritives pour 100 g.
    Column("kcal_100g", Double, nullable=False),
    Column("protein_100g", Double, nullable=False),
    Column("carbs_100g", Double, nullable=False),
    Column("fat_100g", Double, nullable=False),
    # Nombre de personnes ayant scanné le produit : sert de popularité.
    Column("scans", Integer, nullable=False),
    Column("modified", BigInteger),
    # Mots du nom, sans accents ni majuscules (tokenize) : servent au classement.
    Column("name_words", ARRAY(Text), nullable=False),
    # Mots du nom et de la marque (tokenize), séparés par des espaces : servent à la recherche.
    # Le découpage est fait en Python, comme pour les termes cherchés : le parseur de
    # PostgreSQL garderait « mr.noodles », « lait/chocolat » ou « 3.25 » en un seul mot.
    Column("search_text", Text, nullable=False),
    Column(
        "search_vector",
        TSVECTOR,
        Computed("to_tsvector('simple', search_text)", persisted=True),
    ),
    # Index GIN : retrouve rapidement les produits dont un mot commence par le terme cherché.
    Index("ix_products_search_vector", "search_vector", postgresql_using="gin"),
)

# Colonnes fournies pour chaque produit, dans l'ordre des tuples reçus par write_catalog.
PRODUCT_COLUMNS = (
    "code", "name", "brands", "categories_tags", "serving_g",
    "unit_name", "unit_name_plural", "unit_g", "weight_is_estimated",
    "kcal_100g", "protein_100g", "carbs_100g", "fat_100g", "scans", "modified",
)
_COPY_COLUMNS = (*PRODUCT_COLUMNS, "name_words", "search_text")


"""
Crée le schéma `schema` et y copie les produits (tuples ordonnés comme PRODUCT_COLUMNS,
codes uniques). Les colonnes de recherche sont calculées ici, avec les mêmes fonctions
que les termes cherchés. COPY est beaucoup plus rapide qu'une suite d'INSERT.
"""
def write_catalog(connection: Connection, rows: Iterable[tuple], schema: str = CATALOG_SCHEMA) -> None:
    # Le nom du schéma est une constante de ce module, jamais une saisie.
    connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    # Copie de la table (colonnes et index) placée dans le schéma demandé.
    target = MetaData()
    products.to_metadata(target, schema=schema)
    target.create_all(connection)

    cursor = connection.connection.cursor()
    statement = f'COPY "{schema}".products ({", ".join(_COPY_COLUMNS)}) FROM STDIN'
    with cursor.copy(statement) as copy:
        for row in rows:
            name, brands = row[1], row[2]
            search_words = tokenize(f"{name} {brands or ''}")
            copy.write_row((*row, tokenize(name), " ".join(search_words)))


"""
Remplace le catalogue par les produits fournis, dans la transaction de `connection`.
Rien n'est visible avant la fin de la transaction : en cas d'erreur, l'ancien
catalogue reste en place.
"""
def replace_catalog(connection: Connection, rows: Iterable[tuple]) -> None:
    connection.execute(text(f'DROP SCHEMA IF EXISTS "{STAGING_SCHEMA}" CASCADE'))
    write_catalog(connection, rows, STAGING_SCHEMA)
    connection.execute(text(f'ANALYZE "{STAGING_SCHEMA}".products'))

    # Le verrou pris sur l'ancien catalogue n'est gardé que le temps de l'échange.
    connection.execute(text(f'DROP SCHEMA IF EXISTS "{CATALOG_SCHEMA}" CASCADE'))
    connection.execute(text(f'ALTER SCHEMA "{STAGING_SCHEMA}" RENAME TO "{CATALOG_SCHEMA}"'))
