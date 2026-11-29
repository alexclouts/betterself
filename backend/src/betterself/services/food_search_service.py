from betterself.core.exceptions import CatalogUnavailable
from betterself.core.text_search import barcode_candidates, tokenize
from betterself.models.user_models import User
from betterself.repos.food_repo import FoodRepository
from betterself.repos.off_catalog_repo import CatalogProduct, OffCatalogRepository
from betterself.schemas.food_schemas import FoodSearchRead, FoodSearchResult

# Nombre d'aliments de l'historique placés en tête, pour ne pas masquer les autres.
MAX_HISTORY_ON_TOP = 5


"""
Recherche unique dans les aliments de la base et dans le catalogue Open Food Facts.

Les résultats sont triés ensemble par PostgreSQL (FoodRepository.search), sans égard
à leur provenance. Les aliments déjà consignés ou créés par l'utilisateur sont
proposés en premier.
"""
class FoodSearchService:
    def __init__(self, foods: FoodRepository, catalog: OffCatalogRepository):
        self.foods = foods
        self.catalog = catalog

    """
    Retrouve le produit correspondant à un code-barres scanné : d'abord dans les
    aliments de la base, puis dans le catalogue Open Food Facts (sans l'importer).
    Retourne None si le code est inconnu. Lève CatalogUnavailable si le code n'est
    pas dans la base et que le catalogue ne peut pas être consulté.
    """
    def find_by_barcode(self, user: User, code: str) -> FoodSearchResult | None:
        # Un UPC-A est cherché sous ses deux formes : 12 chiffres et EAN-13 (0 en tête).
        codes = barcode_candidates(code)

        match = self.foods.find_by_barcode(user, codes)
        if match is not None:
            food, last_used = match
            return FoodSearchResult.from_food(food, in_history=last_used is not None)

        products = self.catalog.get_many(codes)
        for candidate in codes:
            if candidate in products:
                return FoodSearchResult.from_product(products[candidate])
        return None

    def search(self, user: User, query: str, limit: int = 20) -> FoodSearchRead:
        words = tokenize(query)

        # Sans terme de recherche, on propose l'historique.
        if not words:
            history = self.foods.list_history(user, limit=limit)
            return FoodSearchRead(
                results=[FoodSearchResult.from_food(food, in_history=True) for food in history],
                catalog_available=True,
            )

        catalog_available = self.catalog.is_available()
        hits = self.foods.search(
            user,
            words=words,
            barcodes=barcode_candidates(query),
            with_catalog=catalog_available,
            history_on_top=MAX_HISTORY_ON_TOP,
            limit=limit,
        )

        # Un aliment supprimé ou un catalogue remplacé entre les deux requêtes fait
        # disparaître le résultat, plutôt que de faire échouer la recherche.
        foods = self.foods.get_many([hit.food_id for hit in hits if hit.food_id])
        products = self._get_products([hit.catalog_code for hit in hits if hit.catalog_code])

        results = []
        for hit in hits:
            if hit.food_id in foods:
                results.append(FoodSearchResult.from_food(foods[hit.food_id], in_history=hit.in_history))
            elif hit.catalog_code in products:
                results.append(FoodSearchResult.from_product(products[hit.catalog_code]))
        return FoodSearchRead(results=results, catalog_available=catalog_available)

    def _get_products(self, codes: list[str]) -> dict[str, CatalogProduct]:
        if not codes:
            return {}
        try:
            return self.catalog.get_many(codes)
        except CatalogUnavailable:
            return {}
