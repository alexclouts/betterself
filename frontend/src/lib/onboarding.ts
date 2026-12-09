import type { OnboardingCreate } from "../api/generated/onboardingCreate";
import type { OnboardingFormState,} from "../context/OnboardingContext";
import { heightFieldsToCm, parseDecimal, toKilograms } from "./measurementUnits";

/**
 * Librairie pour la gestion de l’onboarding.
 */

// Construit la requête : poids en kg et taille en cm entière, quelles que soient les unités choisies.
export function buildOnboardingCreate(
    form: OnboardingFormState,
): OnboardingCreate {
    return {
        goal_type: form.goalType as OnboardingCreate["goal_type"],
        pace: form.pace === ""? null: (form.pace as NonNullable<OnboardingCreate["pace"]>),
        first_name: form.firstName,
        birth_year: Number(form.birthYear),
        sex: form.sex as OnboardingCreate["sex"],
        height_cm: Math.round(heightFieldsToCm(form.heightUnit, form)),
        current_weight_kg: toKilograms(parseDecimal(form.currentWeight), form.weightUnit),
        target_weight_kg: form.targetWeight === ""? null : toKilograms(parseDecimal(form.targetWeight), form.weightUnit),
        activity_level:
        form.activityLevel as OnboardingCreate["activity_level"],
        weight_unit: form.weightUnit,
        height_unit: form.heightUnit,
    };
}
