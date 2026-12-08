import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import type { MeasurementRead } from "../../api/generated/measurementRead";
import type { TargetUpdateRead } from "../../api/generated/targetUpdateRead";
import Button from "../../components/ui/Button";
import Input from "../../components/ui/Input";
import { useMeasurements } from "../../hooks/useMeasurements";
import { useUnitPreferences } from "../../hooks/useUnitPreferences";
import { formatLongDate, parseDateKey, todayKey } from "../../lib/date";
import {
  WEIGHT_UNIT_SYMBOLS,
  WeightUnit,
  formatWeight,
  parseDecimal,
  toKilograms,
  weightDecimals,
  weightToText,
} from "../../lib/measurementUnits";
import { queryKeys } from "../../lib/queryClient";
import { notifySaveResult } from "../../lib/targetUpdate";
import { measurementService } from "../../services/measurementService";
import { PageHeader } from "../../components/navigation/PageHeader";
import { RequiredMark } from "../../components/ui/RequiredMark";

// Mêmes bornes que le backend (MeasurementCreate et contraintes de la table measurements).
const MIN_WEIGHT_KG = 30; // exclu
const MAX_WEIGHT_KG = 500; // inclus
const MIN_DATE = "2020-01-01";

// Retourne le message d'erreur du poids saisi dans l'unité choisie, ou null s'il est valide (ou vide).
// Les bornes sont vérifiées en kg, comme le backend, et annoncées dans l'unité choisie.
function validateWeight(raw: string, unit: WeightUnit): string | null {
  if (raw.trim() === "") return null;
  const value = parseDecimal(raw);
  if (!Number.isFinite(value)) return "Valeur invalide.";
  const kg = toKilograms(value, unit);
  if (kg <= MIN_WEIGHT_KG) return `Doit être supérieur à ${formatWeight(MIN_WEIGHT_KG, unit)}.`;
  if (kg > MAX_WEIGHT_KG) return `Maximum ${formatWeight(MAX_WEIGHT_KG, unit)}.`;
  return null;
}

// Retourne le message d'erreur de la date choisie, ou null si elle est valide.
// Les clés "YYYY-MM-DD" se comparent correctement comme des chaînes.
function validateDate(key: string): string | null {
  if (!parseDateKey(key)) return "Date invalide.";
  if (key < MIN_DATE) return "La date doit être postérieure au 1er janvier 2020.";
  if (key > todayKey()) return "La date ne peut pas être dans le futur.";
  return null;
}

/*
 * Enregistrement d'un poids (/measurements/new) ou modification d'une mesure
 * existante (/measurements/:measurementId/edit). En modification, le formulaire
 * attend que la mesure soit chargée pour s'initialiser avec ses valeurs.
 */
export function WeightEntryPage() {
  const navigate = useNavigate();
  const { measurementId } = useParams();
  const { history, latest, isLoading: isLoadingMeasurements, error } = useMeasurements();
  // Le formulaire attend l'unité préférée : sa valeur initiale en dépend.
  const { weightUnit, isLoading: isLoadingUnits } = useUnitPreferences();
  const isLoading = isLoadingMeasurements || isLoadingUnits;
  const formatMeasurement = (kg: number) => formatWeight(kg, weightUnit, weightDecimals(weightUnit));

  const isEditing = measurementId !== undefined;
  const editedMeasurement = isEditing
    ? history.find((measurement) => String(measurement.id) === measurementId) ?? null
    : null;

  // Message de référence sous le titre.
  const reference = isLoading
    ? "Chargement de vos mesures…"
    : error
      ? "Dernière mesure indisponible."
      : isEditing
        ? editedMeasurement
          ? `Valeur enregistrée : ${formatMeasurement(editedMeasurement.weight_kg)} le ${formatLongDate(editedMeasurement.date)}.`
          : null
        : latest
          ? `Dernière mesure : ${formatMeasurement(latest.weight_kg)} le ${formatLongDate(latest.date)}.`
          : "Aucune mesure enregistrée pour l’instant.";

  return (
    <main className="mx-auto w-full max-w-md px-4 py-6">
      <PageHeader onBack={() => navigate(-1)} />

      <h1>{isEditing ? "Modifier une mesure" : "Enregistrer mon poids"}</h1>

      {reference && <p className="text-sm">{reference}</p>}

      {isLoadingUnits ? null : !isEditing ? (
        <WeightForm unit={weightUnit} />
      ) : isLoading ? null : editedMeasurement ? (
        // key : réinitialise le formulaire si on passe d'une mesure à une autre.
        <WeightForm key={editedMeasurement.id} measurement={editedMeasurement} unit={weightUnit} />
      ) : (
        <p className="mt-6 text-danger" role="alert">
          {error ?? "Cette mesure est introuvable."}
        </p>
      )}
    </main>
  );
}

// Exemple de saisie : environ 72,5 kg.
const PLACEHOLDER: Record<WeightUnit, string> = {
  [WeightUnit.kg]: "ex. 72,5",
  [WeightUnit.lbs]: "ex. 160",
};

function WeightForm({ measurement, unit }: { measurement?: MeasurementRead; unit: WeightUnit }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const isEditing = measurement !== undefined;

  const [date, setDate] = useState(measurement?.date ?? todayKey());
  // Poids saisi dans l'unité choisie ; en modification, la valeur enregistrée convertie.
  const initialWeight = measurement ? weightToText(measurement.weight_kg, unit) : "";
  const [weight, setWeight] = useState(initialWeight);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const weightError = validateWeight(weight, unit);
  // Champ intact : on garde le poids enregistré tel quel, sans l'arrondi de la conversion.
  const weightUnchanged = measurement !== undefined && weight === initialWeight;
  const dateError = validateDate(date);
  // En modification, rien à enregistrer tant que les valeurs n'ont pas changé.
  const hasChanges =
    !measurement || date !== measurement.date || !weightUnchanged;
  const canSubmit =
    weight.trim() !== "" && !weightError && !dateError && hasChanges && !isSubmitting;

  async function handleSubmit(event: React.SubmitEvent) {
    event.preventDefault();
    if (!canSubmit) return;

    setIsSubmitting(true);
    setError(null);

    const payload = {
      date,
      weight_kg: measurement && weightUnchanged ? measurement.weight_kg : toKilograms(parseDecimal(weight), unit),
    };

    try {
      let targetUpdate: TargetUpdateRead | null | undefined;
      if (measurement) {
        const updated = await measurementService.updateMeasurement(measurement.id, payload);
        targetUpdate = updated.target_update;
      } else {
        const created = await measurementService.createMeasurement(payload);
        targetUpdate = created.target_update;
      }

      void queryClient.invalidateQueries({ queryKey: queryKeys.measurements.all });
      // Le backend peut avoir recalculé la cible avec ce poids : le résumé doit la recharger.
      void queryClient.invalidateQueries({ queryKey: queryKeys.currentTarget });
      // Pop-up de confirmation, avec la nouvelle cible si elle a changé.
      notifySaveResult(
        isEditing
          ? "Votre mesure a été modifiée avec succès."
          : "Votre mesure a été enregistrée avec succès.",
        targetUpdate,
      );
      // Retour à l'historique (modification) ou à l'accueil (nouvelle mesure).
      // replace : « Retour » ne ramène pas au formulaire.
      navigate(isEditing ? "/measurements" : "/", { replace: true });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : isEditing
            ? "Impossible de modifier cette mesure."
            : "Impossible d’enregistrer cette mesure.",
      );
      setIsSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="mt-6 space-y-4 text-left">
      <label className="block">
        <span className="text-sm font-medium">Date <RequiredMark /></span>
        <Input
          type="date"
          value={date}
          min={MIN_DATE}
          max={todayKey()}
          onChange={(event) => setDate(event.target.value)}
          className="mt-1"
          aria-invalid={dateError !== null}
          required
        />
        {dateError && <span className="mt-1 block text-sm text-danger">{dateError}</span>}
      </label>

      <label className="block">
        <span className="text-sm font-medium">Poids ({WEIGHT_UNIT_SYMBOLS[unit]}) <RequiredMark /></span>
        <Input
          type="text"
          inputMode="decimal"
          placeholder={PLACEHOLDER[unit]}
          value={weight}
          onChange={(event) => setWeight(event.target.value)}
          className="mt-1"
          aria-invalid={weightError !== null}
          required
        />
        {weightError && <span className="mt-1 block text-sm text-danger">{weightError}</span>}
      </label>

      {error && <p className="text-danger" role="alert">{error}</p>}

      <Button type="submit" className="w-full mt-2 font-bold" disabled={!canSubmit}>
        {isSubmitting ? "Enregistrement…" : "Enregistrer"}
      </Button>
    </form>
  );
}
