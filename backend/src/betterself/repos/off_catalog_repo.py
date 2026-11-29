from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import Text, any_, case, false, func, literal, select
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Session

from betterself.core.exceptions import CatalogUnavailable
from betterself.models.catalog_models import CATALOG_SCHEMA, products

# Les valeurs nutritionnelles d'Open Food Facts sont exprimées pour 100 g.
REFERENCE_WEIGHT_G = Decimal("100.00")

# Longueur maximale des colonnes `name` et `brand` de la table `foods`.
MAX_TEXT_LENGTH = 255

# Portions jugées plausibles : les données participatives contiennent des erreurs.
MIN_SERVING_G = 1
MAX_SERVING_G = 1000

# Longueur maximale des colonnes `unit_name` et `unit_name_plural`.
MAX_UNIT_LENGTH = 50

# Colonnes lues pour construire un CatalogProduct, dans l'ordre attendu par _to_product.
PRODUCT_COLUMNS = (
    products.c.code, products.c.name, products.c.brands, products.c.serving_g,
    products.c.unit_name, products.c.unit_name_plural, products.c.unit_g,
    products.c.weight_is_estimated, products.c.kcal_100g, products.c.protein_100g,
    products.c.carbs_100g, products.c.fat_100g, products.c.scans,
)


"""
Produit du catalogue Open Food Facts, déjà converti aux unités de BetterSelf.
"""
@dataclass(frozen=True)
class CatalogProduct:
    code: str
    name: str
    brand: str | None
    serving_g: Decimal | None
    unit_name: str | None
    unit_name_plural: str | None
    unit_g: Decimal | None
    weight_is_estimated: bool
    reference_weight_g: Decimal
    calories_kcal: Decimal
    protein_g: Decimal
    carbohydrates_g: Decimal
    fat_g: Decimal
    popularity: int


def _to_decimal(value: float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


# Retourne la portion, ou None si elle est absente ou invraisemblable.
def _to_serving(value: float | None) -> Decimal | None:
    if value is None or not MIN_SERVING_G <= value <= MAX_SERVING_G:
        return None
    return _to_decimal(value)


def _to_product(row: tuple) -> CatalogProduct:
    (
        code, name, brands, serving_g,
        unit_name, unit_name_plural, unit_g, weight_is_estimated,
        kcal, protein, carbs, fat, scans,
    ) = row
    brand = (brands or "").strip()[:MAX_TEXT_LENGTH]
    # L'unité n'est gardée que complète, comme l'exige la contrainte de `foods`.
    has_unit = bool(unit_name and unit_name_plural and unit_g and unit_g > 0)

    return CatalogProduct(
        code=code,
        name=name.strip()[:MAX_TEXT_LENGTH],
        brand=brand or None,
        serving_g=_to_serving(serving_g),
        unit_name=unit_name[:MAX_UNIT_LENGTH] if has_unit else None,
        unit_name_plural=unit_name_plural[:MAX_UNIT_LENGTH] if has_unit else None,
        unit_g=_to_decimal(unit_g) if has_unit else None,
        weight_is_estimated=bool(weight_is_estimated),
        reference_weight_g=REFERENCE_WEIGHT_G,
        calories_kcal=_to_decimal(kcal),
        protein_g=_to_decimal(protein),
        carbohydrates_g=_to_decimal(carbs),
        fat_g=_to_decimal(fat),
        popularity=scans or 0,
    )


"""
Consulte, en lecture seule, le catalogue construit à partir de l'export Open Food
Facts (models/catalog_models.py). Lève `CatalogUnavailable` si le catalogue n'a
pas encore été construit dans cette base de données.
"""
class OffCatalogRepository:
    def __init__(self, db: Session):
        self.db = db

    """
    Vérifie que le catalogue existe et que l'application peut le lire, sans erreur SQL :
    une erreur annulerait la transaction en cours. Les droits sont vérifiés aussi, car
    ils disparaissent si le schéma est recréé sans les accorder de nouveau (voir README).
    CASE garantit l'ordre : la table n'est cherchée qu'avec l'accès au schéma.
    """
    def is_available(self) -> bool:
        schema = func.to_regnamespace(CATALOG_SCHEMA)
        table = func.to_regclass(f"{CATALOG_SCHEMA}.{products.name}")
        readable = case(
            (~func.coalesce(func.has_schema_privilege(schema, "USAGE"), false()), false()),
            else_=func.coalesce(func.has_table_privilege(table, "SELECT"), false()),
        )
        return bool(self.db.scalar(select(readable)))

    # Retourne un produit selon son code-barres exact.
    def get(self, code: str) -> CatalogProduct | None:
        return self.get_many([code]).get(code)

    # Retourne les produits portant ces codes-barres, indexés par code.
    def get_many(self, codes: Iterable[str]) -> dict[str, CatalogProduct]:
        if not self.is_available():
            raise CatalogUnavailable("Le catalogue n'a pas été construit.")

        # Un seul paramètre (un tableau) : PostgreSQL limite une requête à 65 535 paramètres.
        searched = literal(list(codes), ARRAY(Text))
        rows = self.db.execute(select(*PRODUCT_COLUMNS).where(products.c.code == any_(searched)))
        return {row.code: _to_product(tuple(row)) for row in rows}
