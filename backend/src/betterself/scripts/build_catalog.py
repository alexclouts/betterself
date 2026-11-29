import sys
from pathlib import Path

import duckdb

from betterself.core.database import engine
from betterself.core.serving_units import parse_serving, unit_for_product
from betterself.models.catalog_models import replace_catalog

"""
Construit le catalogue Open Food Facts dans PostgreSQL (schéma « catalog ») à
partir de l'export CSV. La base est celle de DATABASE_URL.

Garde les produits vendus au Canada dont les valeurs nutritives sont complètes
et plausibles, et tire de `serving_size` l'unité propre à l'aliment (tranche,
barre, tasse…) avec son poids. Une portion en volume reçoit la mesure de
cuisine correspondante, et un liquide sans unité une tasse (250 ml ≈ 250 g).
Le catalogue précédent est conservé si l'export contient trop peu de produits.

Le nouveau catalogue remplace l'ancien d'un seul coup (voir replace_catalog) :
l'application peut rester en marche pendant la mise à jour.

Usage (depuis backend/) :
    uv run --group catalog python -m betterself.scripts.build_catalog <dossier> [minimum]
où <dossier> contient raw/products.csv.gz.
"""

MIN_PRODUCTS = 10_000

QUERY = r"""
WITH p AS (
  SELECT code, trim(product_name) AS name, brands, categories_tags,
         serving_size,
         TRY_CAST(serving_quantity AS DOUBLE) AS serving_g,
         COALESCE(TRY_CAST("energy-kcal_100g" AS DOUBLE),
                  TRY_CAST("energy-kj_100g" AS DOUBLE) / 4.184) AS kcal,
         TRY_CAST(proteins_100g AS DOUBLE) AS protein,
         TRY_CAST(carbohydrates_100g AS DOUBLE) AS carbs,
         TRY_CAST(fat_100g AS DOUBLE) AS fat,
         COALESCE(TRY_CAST(unique_scans_n AS INTEGER), 0) AS scans,
         TRY_CAST(last_modified_t AS BIGINT) AS modified
  FROM read_csv(?, delim='\t', header=true, quote='', escape='',
                all_varchar=true, null_padding=true, ignore_errors=true,
                max_line_size=1000000)
  WHERE list_contains(string_split(countries_tags, ','), 'en:canada')
)
SELECT code, name, brands, categories_tags, serving_size, serving_g,
       kcal, protein, carbs, fat, scans, modified
FROM p
WHERE name <> '' AND kcal BETWEEN 0 AND 900
  AND protein BETWEEN 0 AND 100 AND carbs BETWEEN 0 AND 100
  AND fat BETWEEN 0 AND 100 AND protein + carbs + fat <= 105
"""


# Remplace `serving_size` par l'unité, son poids et l'indicateur de poids estimé.
def to_catalog_row(row: tuple) -> tuple:
    code, name, brands, categories, serving_size, serving_g, *nutrition = row
    info = parse_serving(serving_size)
    unit = unit_for_product(info, categories, serving_g)
    weight_is_estimated = info.serving_is_volume or (unit is not None and unit.is_estimated)
    return (
        code, name, brands, categories, serving_g,
        unit.singular if unit else None,
        unit.plural if unit else None,
        unit.grams if unit else None,
        weight_is_estimated,
        *nutrition,
    )


# PostgreSQL refuse le caractère nul dans un texte; l'export participatif peut en contenir.
def _without_nul(value):
    return value.replace("\x00", "") if isinstance(value, str) else value


# Lit l'export et retourne les produits retenus, un seul par code-barres (le premier).
# Un produit sans code-barres est ignoré : il ne pourrait pas être importé.
def read_export(src: Path) -> list[tuple]:
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'")
    con.execute("SET preserve_insertion_order=false")
    con.execute("SET threads=2")

    products: dict[str, tuple] = {}
    for row in con.execute(QUERY, [str(src)]).fetchall():
        row = to_catalog_row(tuple(_without_nul(value) for value in row))
        if row[0]:
            products.setdefault(row[0], row)
    return list(products.values())


def main() -> None:
    root = Path(sys.argv[1])
    minimum = int(sys.argv[2]) if len(sys.argv) > 2 else MIN_PRODUCTS

    rows = read_export(root / "raw" / "products.csv.gz")
    if len(rows) < minimum:
        sys.exit(f"Seulement {len(rows)} produits : ancien catalogue conservé.")

    with engine.begin() as connection:
        replace_catalog(connection, rows)

    with_unit = sum(1 for row in rows if row[5])
    estimated = sum(1 for row in rows if row[8])
    print(f"{len(rows)} produits dans le catalogue ({with_unit} avec une unité, {estimated} à poids estimé)")


if __name__ == "__main__":
    main()
