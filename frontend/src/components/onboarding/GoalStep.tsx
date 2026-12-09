import { useOnboarding } from "../../context/useOnboarding";
import Button from "../../components/ui/Button";
import Select from "../../components/ui/Select";
import Input from "../ui/Input";
import type { GoalPace } from "../../api/generated/goalPace";
import { WEIGHT_UNIT_SYMBOLS, paceLabel, weightBounds } from "../../lib/measurementUnits";

type GoalStepProps = {
    onBack: () => void;
    onNext: () => void;
    isSubmitting?: boolean;
};

const goals = [
    {
        value: "lose_weight",
        label: "Perdre du poids",
    },
    {
        value: "maintain_weight",
        label: "Maintenir mon poids",
    },
    {
        value: "gain_muscle",
        label: "Prendre du muscle",
    },
];

const paces: GoalPace[] = ["slow", "moderate", "aggressive"];

export function GoalStep({
    onBack,
    onNext,
}: GoalStepProps) {
    const { 
        form, 
        updateForm,
        previewGoal,
        isSubmitting,
        error
    } = useOnboarding();

    // Vérifie si l'objectif sélectionné est un objectif de changement de poids (perte de poids ou gain de muscle)
    const isWeightChangeGoal = form.goalType === "lose_weight" || form.goalType === "gain_muscle";

    // Poids saisis dans l'unité choisie à l'étape précédente.
    const unit = form.weightUnit;
    const bounds = weightBounds(unit);

    const handleSubmit = async (event: React.SubmitEvent<HTMLFormElement>) => {
        event.preventDefault();
    
        try {
            await previewGoal();
            onNext();
        } catch {
        // L’erreur est déjà enregistrée dans le contexte.
        }
    };

  return (
    <form
      className="space-y-4 space-x-4"
      onSubmit={handleSubmit}
    >
      <h2>
        Votre objectif principal
      </h2>

      <div>
        <label
          htmlFor="goal"
          className="mb-2 mt-10 block"
        >
          Choisis ton objectif
        </label>

       <Select
          id="goal"
          name="goal"
          value={form.goalType}
          onChange={(event) => {
            updateForm({
              goalType: event.target.value as typeof form.goalType,
              pace: "",
              targetWeight: "",
            });
          }}
          required
        >
          <option value="" disabled>
            Sélectionne un objectif
          </option>

          {goals.map((goal) => (
            <option
              key={goal.value}
              value={goal.value}
            >
              {goal.label}
            </option>
          ))}
        </Select>
      </div>

      <div>
        <label
          htmlFor="currentWeight"
          className="mb-2 block"
        >
          Poids actuel ({WEIGHT_UNIT_SYMBOLS[unit]})
        </label>

        <Input
          id="currentWeight"
          name="currentWeight"
          type="number"
          min={bounds.min}
          max={bounds.max}
          step="0.1"
          value={form.currentWeight}
          onChange={(event) => {
            updateForm({
              currentWeight: event.target.value,
            });
          }}
          required
        />
      </div>

      {isWeightChangeGoal && (
        <>
          <div>
            <label
              htmlFor="targetWeight"
              className="mb-2 block"
            >
              Poids cible ({WEIGHT_UNIT_SYMBOLS[unit]})
            </label>

            <Input
              id="targetWeight"
              name="targetWeight"
              type="number"
              min={bounds.min}
              max={bounds.max}
              step="0.1"
              value={form.targetWeight}
              onChange={(event) => {
                updateForm({
                  targetWeight: event.target.value,
                });
              }}
              required
            />
          </div>

          <div>
            <label
              htmlFor="pace"
              className="mb-2 block"
            >
              Rythme souhaité
            </label>

            <Select
              id="pace"
              name="pace"
              value={form.pace}
              onChange={(event) => {
                updateForm({
                  pace: event.target.value as typeof form.pace,
                });
              }}
              required
            >
              <option value="" disabled>
                Sélectionne un rythme
              </option>

              {paces.map((pace) => (
                <option
                  key={pace}
                  value={pace}
                >
                  {paceLabel(pace, unit)}
                </option>
              ))}
            </Select>
          </div>
        </>
      )}

        {error && (
            <p className="text-danger" role="alert">
                {error}
            </p>
        )}

      <div className="flex gap-3 justify-center">
        <Button
          variant="secondary"
          className="font-bold mt-4 px-8"
          onClick={onBack}
          disabled={isSubmitting}
          type="button"
        >
          Retour
        </Button>

        <Button
          variant="primary"
          className="font-bold mt-4 px-8"
          type="submit"
          disabled={isSubmitting}
        >
          {isSubmitting ? "Calcul en cours…" : "Continuer"}
        </Button>
      </div>
    </form>
  );
}