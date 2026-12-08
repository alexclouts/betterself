import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { BarcodeScanner } from "../journal/BarcodeScanner";
import { ManualBarcodeForm } from "../journal/ManualBarcodeForm";
import Button from "../ui/Button";
import { queryKeys } from "../../lib/queryClient";
import type { PickedFood } from "../../lib/recipe";
import { foodService } from "../../services/foodService";
import { PageHeader } from "../navigation/PageHeader";

// Issue d'un scan qui n'ouvre pas la fiche de l'ingrédient.
type ScanProblem = "unknown" | "catalog_unavailable" | "already_added";

type ScanOutcome = { code: string } & ({ food: PickedFood } | { problem: ScanProblem });

type IngredientBarcodeScanProps = {
  // Aliments déjà dans la recette : l'API refuse les doublons.
  excludedFoodIds: Set<string>;
  onPick: (food: PickedFood) => void;
  onBack: () => void;
};

const PROBLEM_TEXT: Record<ScanProblem, { title: string; message: (code: string) => string }> = {
  unknown: {
    title: "Produit inconnu",
    message: (code) =>
      `Aucun aliment ne correspond au code ${code}. Cherchez-le par son nom, ou créez-le depuis le journal pour qu’il soit reconnu à votre prochain scan.`,
  },
  catalog_unavailable: {
    title: "Catalogue indisponible pour le moment",
    message: (code) =>
      `Le code ${code} n’a pas pu être vérifié dans le catalogue. Réessayez plus tard ou cherchez l’aliment par son nom.`,
  },
  already_added: {
    title: "Déjà dans la recette",
    message: () => "Cet aliment fait déjà partie de la recette. Modifiez sa quantité depuis la recette.",
  },
};

/*
 * Ajout d'un ingrédient par son code-barres (scanné ou saisi), sur le modèle du
 * scan du journal. Le produit trouvé ouvre directement la fiche de l'ingrédient
 * (un produit du catalogue est d'abord importé). Créer un aliment quitterait la
 * page et ferait perdre le brouillon : on renvoie plutôt à la recherche.
 */
export function IngredientBarcodeScan({ excludedFoodIds, onPick, onBack }: IngredientBarcodeScanProps) {
  const queryClient = useQueryClient();
  // Change à chaque « Scanner un autre produit » : redémarre la caméra.
  const [scanKey, setScanKey] = useState(0);

  const lookup = useMutation({
    mutationFn: async (code: string): Promise<ScanOutcome> => {
      const lookup = await foodService.findByBarcode(code);
      if (lookup.status !== "found") return { code, problem: lookup.status };

      const { result } = lookup;
      if (result.food_id) {
        if (excludedFoodIds.has(result.food_id)) return { code, problem: "already_added" };
        return { code, food: { ...result, id: result.food_id } };
      }
      if (!result.catalog_code) return { code, problem: "unknown" };
      const food = await foodService.importCatalogProduct(result.catalog_code);
      void queryClient.invalidateQueries({ queryKey: queryKeys.foods.all });
      if (excludedFoodIds.has(food.id)) return { code, problem: "already_added" };
      return { code, food };
    },
    onSuccess: (outcome) => {
      if ("food" in outcome) onPick(outcome.food);
    },
  });

  const outcome = lookup.data;
  const problem = outcome && "problem" in outcome ? outcome : null;
  // Après un succès, la fiche de l'ingrédient s'ouvre : la caméra reste éteinte d'ici là.
  const isScanning = lookup.isIdle;

  function scanAgain() {
    lookup.reset();
    setScanKey((key) => key + 1);
  }

  return (
    <>
      <PageHeader onBack={onBack} backLabel="Retour à la recherche" />

      <h1>Scanner un ingrédient</h1>

      {isScanning && <BarcodeScanner key={scanKey} onDetected={lookup.mutate} />}

      {lookup.isPending && (
        <p className="mt-6 text-center" role="status">
          Recherche du produit {lookup.variables}…
        </p>
      )}

      {lookup.error && (
        <div className="mt-6 space-y-4" role="alert">
          <p className="text-danger">{lookup.error.message}</p>
          <Button type="button" className="w-full font-bold" onClick={scanAgain}>
            Réessayer
          </Button>
        </div>
      )}

      {problem && (
        <div className="mt-6 space-y-4 rounded-2xl bg-surface p-4" role="status">
          <p className="font-semibold text-foreground">{PROBLEM_TEXT[problem.problem].title}</p>
          <p className="text-sm">{PROBLEM_TEXT[problem.problem].message(problem.code)}</p>
          <Button type="button" className="w-full font-bold" onClick={scanAgain}>
            Scanner un autre produit
          </Button>
          <Button type="button" variant="ghost" className="w-full" onClick={onBack}>
            Rechercher par nom
          </Button>
        </div>
      )}

      {isScanning && <ManualBarcodeForm onSubmit={lookup.mutate} />}
    </>
  );
}
