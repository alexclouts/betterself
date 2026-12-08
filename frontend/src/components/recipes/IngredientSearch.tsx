import { useState } from "react";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { FoodSearchResult } from "../../api/generated/foodSearchResult";
import { FoodResultItem } from "../journal/FoodResultItem";
import Button from "../ui/Button";
import Input from "../ui/Input";
import ScanIcon from "../ui/ScanIcon";
import { useDebouncedValue } from "../../hooks/useDebouncedValue";
import { queryKeys } from "../../lib/queryClient";
import type { PickedFood } from "../../lib/recipe";
import { foodService } from "../../services/foodService";
import { PageHeader } from "../navigation/PageHeader";

// Mêmes réglages que la recherche du journal.
const MIN_SEARCH_LENGTH = 2;
const SEARCH_DELAY_MS = 300;
const VISIBLE_RESULTS = 10;
const HISTORY_RESULTS = 3;

type IngredientSearchProps = {
  // Aliments déjà dans la recette : l'API refuse les doublons.
  excludedFoodIds: Set<string>;
  onPick: (food: PickedFood) => void;
  onScan: () => void;
  onBack: () => void;
};

/*
 * Recherche d'un ingrédient, sur le modèle de « Ajouter un aliment » du journal :
 * historique sans recherche, puis aliments créés et catalogue.
 */
export function IngredientSearch({ excludedFoodIds, onPick, onScan, onBack }: IngredientSearchProps) {
  const queryClient = useQueryClient();
  const [query, setQuery] = useState("");
  const [isExpanded, setIsExpanded] = useState(false);

  const searchTerm = useDebouncedValue(query.trim(), SEARCH_DELAY_MS);
  const isSearching = searchTerm.length >= MIN_SEARCH_LENGTH;
  const apiTerm = isSearching ? searchTerm : "";

  const searchQuery = useQuery({
    queryKey: queryKeys.foods.search(apiTerm),
    queryFn: ({ signal }) => foodService.searchFoods(apiTerm, signal),
    placeholderData: keepPreviousData,
    staleTime: 5 * 60_000,
  });

  // Un produit du catalogue est copié dans les aliments seulement lorsqu'il est choisi.
  const importMutation = useMutation({
    mutationFn: (code: string) => foodService.importCatalogProduct(code),
    onSuccess: (food) => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.foods.all });
      onPick(food);
    },
  });

  const results = (searchQuery.data?.results ?? []).filter(
    (food) => !food.food_id || !excludedFoodIds.has(food.food_id),
  );
  const visibleResults = !isSearching
    ? results.slice(0, HISTORY_RESULTS)
    : isExpanded
      ? results
      : results.slice(0, VISIBLE_RESULTS);
  const hiddenCount = isSearching ? results.length - visibleResults.length : 0;
  const hasNoResults =
    isSearching && searchQuery.isSuccess && !searchQuery.isPlaceholderData && results.length === 0;
  const error = searchQuery.error?.message ?? importMutation.error?.message ?? null;

  function handleSelect(food: FoodSearchResult) {
    if (food.food_id) {
      onPick({ ...food, id: food.food_id });
    } else if (food.catalog_code) {
      importMutation.mutate(food.catalog_code);
    }
  }

  return (
    <>
      <PageHeader onBack={onBack} backLabel="Retour à la recette" />

      <h1>Ajouter un ingrédient</h1>

      {/* Recherche et scan collés sous l'en-tête : on peut chercher à nouveau sans remonter. */}
      <div className="sticky top-[calc(3.5rem+var(--safe-top))] z-30 -mx-4 mt-2 flex items-center gap-2 bg-[var(--bg)] px-4 py-2">
        <Input
          type="search"
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
            setIsExpanded(false);
          }}
          placeholder="Rechercher un aliment"
          aria-label="Rechercher un aliment"
          className="w-full min-w-0 flex-1 border px-4 py-3"
          autoFocus
        />
        <button
          type="button"
          onClick={onScan}
          aria-label="Scanner un code-barres"
          title="Scanner un code-barres"
          className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-tertiary text-white hover:bg-tertiary-dark"
        >
          <ScanIcon className="h-6 w-6" />
        </button>
      </div>

      {isSearching && searchQuery.isFetching && <p className="mt-4">Recherche…</p>}

      {error && (
        <p className="mt-4 text-danger" role="alert">
          {error}
        </p>
      )}

      {!isSearching && visibleResults.length > 0 && (
        <h2 id="ingredient-history-heading" className="mt-6 mb-2 text-left text-xl">
          Historique
        </h2>
      )}

      {visibleResults.length > 0 && (
        <ul
          {...(isSearching
            ? { "aria-label": "Résultats de la recherche" }
            : { "aria-labelledby": "ingredient-history-heading" })}
          className={`${isSearching ? "mt-6" : ""} divide-y divide-border overflow-hidden bg-surface`}
        >
          {visibleResults.map((food) => (
            <FoodResultItem
              key={food.food_id ?? food.catalog_code}
              food={food}
              onSelect={() => handleSelect(food)}
              disabled={importMutation.isPending}
              isPending={importMutation.isPending && importMutation.variables === food.catalog_code}
            />
          ))}
        </ul>
      )}

      {hiddenCount > 0 && (
        <Button
          type="button"
          variant="ghost"
          onClick={() => setIsExpanded(true)}
          className="mt-2 w-full text-sm"
        >
          Afficher {hiddenCount} résultat{hiddenCount > 1 ? "s" : ""} de plus
        </Button>
      )}

      {hasNoResults && <p className="mt-4">Aucun aliment trouvé pour « {searchTerm} ».</p>}

      {visibleResults.some((food) => food.source === "open_food_facts") && (
        <p className="mt-12 text-xs">
          Contient des données d’
          <a href="https://world.openfoodfacts.org" target="_blank" rel="noreferrer" className="underline">
            Open Food Facts
          </a>
          , offertes sous la licence{" "}
          <a href="https://opendatacommons.org/licenses/odbl/1-0/" target="_blank" rel="noreferrer" className="underline">
            Open Database License (ODbL)
          </a>
          .
        </p>
      )}
    </>
  );
}
