import { useOnboarding } from "../../context/useOnboarding";
import Input from "../ui/Input";
import Select from "../ui/Select";
import Button from "../ui/Button";
import { HeightInput } from "../ui/HeightInput";
import { SegmentedControl } from "../ui/SegmentedControl";
import { MIN_AGE, maxBirthYear } from "../../lib/terms";
import {
  HEIGHT_UNIT_OPTIONS,
  WEIGHT_UNIT_OPTIONS,
  convertHeightFields,
  convertWeightText,
  heightFieldsToCm,
  type HeightUnit,
  type WeightUnit,
} from "../../lib/measurementUnits";

// Mêmes bornes que le backend (OnboardingCreate).
const MIN_HEIGHT_CM = 100;
const MAX_HEIGHT_CM = 250;

type ProfileStepProps = {
  onNext: () => void;
  isSubmitting?: boolean;
};

export function ProfileStep({
  onNext,
  isSubmitting = false,
}: ProfileStepProps) {
  const { form, updateForm } = useOnboarding();

  // Âge minimal des conditions d'utilisation : message dès qu'une année complète est trop récente.
  const birthYearTooRecent =
    /^\d{4}$/.test(form.birthYear) && Number(form.birthYear) > maxBirthYear();

  // Taille saisie, ramenée en cm (NaN tant qu'elle est incomplète).
  const heightCm = heightFieldsToCm(form.heightUnit, form);
  const heightEntered = form.heightUnit === "cm" ? form.heightCm.trim() !== "" : form.heightFeet.trim() !== "";
  const heightInvalid =
    heightEntered && !(heightCm >= MIN_HEIGHT_CM && heightCm <= MAX_HEIGHT_CM);

  const isFormValid =
    form.firstName.trim().length > 0 &&
    form.birthYear !== "" &&
    !birthYearTooRecent &&
    form.sex !== "" &&
    heightEntered &&
    !heightInvalid &&
    form.activityLevel !== "";

  // Changer d'unité convertit les valeurs déjà saisies plutôt que de les effacer.
  function changeWeightUnit(weightUnit: WeightUnit) {
    updateForm({
      weightUnit,
      currentWeight: convertWeightText(form.currentWeight, form.weightUnit, weightUnit),
      targetWeight: convertWeightText(form.targetWeight, form.weightUnit, weightUnit),
    });
  }

  function changeHeightUnit(heightUnit: HeightUnit) {
    updateForm({
      ...convertHeightFields(form, form.heightUnit, heightUnit),
      heightUnit,
    });
  }

  function handleSubmit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!isFormValid || isSubmitting) {
      return;
    }

    onNext();
  }

  return (
    <form
      className="space-y-4"
      onSubmit={handleSubmit}
    >
      <h2>
        Vos informations
      </h2>

      <fieldset className="mt-10 space-y-2">
        <legend className="mb-1 block">
          Unités de mesure
        </legend>

        <div className="flex items-center justify-between gap-3">
          <span>Poids</span>
          <SegmentedControl
            label="Unité de poids"
            options={WEIGHT_UNIT_OPTIONS}
            value={form.weightUnit}
            onChange={changeWeightUnit}
            color="neutral"
            stretch
            className="w-36"
          />
        </div>

        <div className="flex items-center justify-between gap-3">
          <span>Taille</span>
          <SegmentedControl
            label="Unité de taille"
            options={HEIGHT_UNIT_OPTIONS}
            value={form.heightUnit}
            onChange={changeHeightUnit}
            color="neutral"
            stretch
            className="w-36"
          />
        </div>

        <p className="text-sm text-muted">
          Modifiable plus tard dans votre profil.
        </p>
      </fieldset>

      <div>
        <label
          htmlFor="firstName"
          className="mb-1 block"
        >
          Prénom
        </label>

        <Input
          id="firstName"
          name="firstName"
          value={form.firstName}
          onChange={(e) =>
            updateForm({
              firstName: e.target.value,
            })
          }
          required
        />
      </div>

      <div>
        <label
          htmlFor="birthYear"
          className="mb-1 block"
        >
          Année de naissance
        </label>

        <Input
          id="birthYear"
          name="birthYear"
          type="number"
          min={1900}
          max={maxBirthYear()}
          value={form.birthYear}
          onChange={(e) =>
            updateForm({
              birthYear: e.target.value,
            })
          }
          aria-invalid={birthYearTooRecent}
          aria-describedby={birthYearTooRecent ? "birthYear-error" : undefined}
          required
        />
        {birthYearTooRecent && (
          <p id="birthYear-error" className="mt-1 text-sm text-danger" role="alert">
            Vous devez avoir au moins {MIN_AGE} ans pour utiliser BetterSelf.
          </p>
        )}
      </div>

      <div>
        <label
          htmlFor="sex"
          className="mb-1 block"
        >
          Sexe
        </label>

        <Select
          id="sex"
          name="sex"
          value={form.sex}
          onChange={(e) =>
            updateForm({
              sex: e.target.value as typeof form.sex,
            })
          }
          required
        >
          <option value="" disabled>
            Sélectionne une option
          </option>

          <option value="male">
            Homme
          </option>

          <option value="female">
            Femme
          </option>

          <option value="other">
            Autre
          </option>
        </Select>
      </div>

      <div>
        <label
          htmlFor="heightCm"
          className="mb-1 block"
        >
          Taille ({form.heightUnit === "cm" ? "cm" : "pieds et pouces"})
        </label>

        <HeightInput
          id="heightCm"
          unit={form.heightUnit}
          value={form}
          onChange={updateForm}
          invalid={heightInvalid}
          describedBy={heightInvalid ? "height-error" : undefined}
        />
        {heightInvalid && (
          <p id="height-error" className="mt-1 text-sm text-danger" role="alert">
            {form.heightUnit === "cm"
              ? `Entre ${MIN_HEIGHT_CM} et ${MAX_HEIGHT_CM} cm.`
              : "Entre 3 pi 4 po et 8 pi 2 po (pouces de 0 à 11)."}
          </p>
        )}
      </div>

      <div>
        <label
          htmlFor="activityLevel"
          className="mb-1 block"
        >
          Niveau d’activité
        </label>

        <Select
          id="activityLevel"
          name="activityLevel"
          value={form.activityLevel}
          onChange={(e) =>
            updateForm({
              activityLevel: e.target.value as typeof form.activityLevel,
            })
          }
          required
        >
          <option value="" disabled>
            Sélectionne une option
          </option>

          <option value="sedentary">
            Sédentaire
          </option>

          <option value="lightly_active">
            Légèrement actif
          </option>

          <option value="moderately_active">
            Modérément actif
          </option>

          <option value="very_active">
            Très actif
          </option>

          <option value="extremely_active">
            Extrêmement actif
          </option>
        </Select>
      </div>

      <Button
        type="submit"
        variant="primary"
        className="bg-primary font-bold hover:bg-primary-dark mt-4 px-8"
        disabled={!isFormValid || isSubmitting}
      >
        {isSubmitting ? "Enregistrement…" : "Continuer"}
      </Button>
    </form>
  );
}