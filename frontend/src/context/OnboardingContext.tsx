import {
  useCallback,
  useEffect,
  useMemo,
  useState,
} from "react";
import type { ReactNode } from "react";

import { onboardingService} from "../services/onboardingService";

import type { OnboardingStatusRead } from "../api/generated/onboardingStatusRead";
import type { GoalPreviewRead } from "../api/generated/goalPreviewRead";
import type { GoalType } from "../api/generated/goalType";
import type { GoalPace } from "../api/generated/goalPace";
import type { Sex } from "../api/generated/sex";
import type { ActivityLevel } from "../api/generated/activityLevel";
import { HeightUnit, WeightUnit } from "../lib/measurementUnits";

import { useAuthStore } from "../stores/authStore";
import { buildOnboardingCreate } from "../lib/onboarding";
import { OnboardingContext } from "./useOnboarding";

export type OnboardingStep =
  | "profile"
  | "goal"
  | "review";

// État du formulaire d’onboarding. Poids et taille sont saisis dans les unités
// choisies (weightUnit, heightUnit) et convertis en kg et en cm à l’envoi.
export type OnboardingFormState = {
    goalType: GoalType | "";
    pace: GoalPace | "";
    firstName: string;
    birthYear: string;
    sex: Sex | "";
    weightUnit: WeightUnit;
    heightUnit: HeightUnit;
    heightCm: string;
    heightFeet: string;
    heightInches: string;
    currentWeight: string;
    targetWeight: string;
    activityLevel: ActivityLevel | "";
};


// État initial du formulaire d’onboarding.
const initialForm: OnboardingFormState = {
  goalType: "",
  pace: "",
  firstName: "",
  birthYear: "",
  sex: "",
  weightUnit: WeightUnit.kg,
  heightUnit: HeightUnit.cm,
  heightCm: "",
  heightFeet: "",
  heightInches: "",
  currentWeight: "",
  targetWeight: "",
  activityLevel: "",
};

// Étape initiale de l’onboarding.
const initialStep: OnboardingStep = "profile";


// Fournit le contexte pour l’onboarding, incluant l’état du formulaire, le statut, l’aperçu de l’objectif et les actions associées.
export function OnboardingProvider({
  children,
}: {
  children: ReactNode;
}) {
    const [form, setForm] = useState<OnboardingFormState>(initialForm);
    const [status, setStatus] = useState<OnboardingStatusRead | null>(null);
    const [goalPreview, setGoalPreview] = useState<GoalPreviewRead | null>(
        null,
    );
    const [currentStep, setCurrentStep] = useState<OnboardingStep>(
        initialStep,
    );
    const [isLoadingStatus, setIsLoadingStatus] = useState(true);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const updateForm = useCallback(
        (patch: Partial<OnboardingFormState>) => {
        setForm((current) => ({
            ...current,
            ...patch,
        }));
        },
        [],
    );

    // Rafraîchit le statut de l’onboarding.
    const refreshStatus = useCallback(async (): Promise<OnboardingStatusRead> => {
        const accessToken = useAuthStore.getState().accessToken;

        if (!accessToken) {
            throw new Error("Utilisateur non authentifié.");
        }
        setIsLoadingStatus(true);
        setError(null);

        try {
            const nextStatus = await onboardingService.getOnboardingStatus();
            console.log("Refreshing onboarding status:");
            setStatus(nextStatus);
            return nextStatus;

        } catch (caughtError) {
            const message =
                caughtError instanceof Error? caughtError.message: "Impossible de récupérer l’état de l’onboarding.";

            setError(message);
            throw caughtError;
        } finally {
            setIsLoadingStatus(false);
        }
    }, []);

    // Prévisualise l’objectif basé sur le formulaire actuel.
    const previewGoal = useCallback(async (): Promise<GoalPreviewRead> => {
        setIsSubmitting(true);
        setError(null);

        try {
            const payload = buildOnboardingCreate(form);
            const preview = await onboardingService.getGoalPreview(payload);

            setGoalPreview(preview);
            return preview;

        } catch (caughtError) {
            const message =
                caughtError instanceof Error? caughtError.message: "Impossible de calculer l’aperçu de votre objectif.";

            setError(message);
            throw caughtError;

        } finally {
            setIsSubmitting(false);
        }
    }, [form]);

    const submitOnboarding = useCallback(
        async (): Promise<OnboardingStatusRead> => {
            setIsSubmitting(true);
            setError(null);

            try {
                const payload = buildOnboardingCreate(form);
                const nextStatus = await onboardingService.completeOnboarding(payload);

                setStatus(nextStatus);
                return nextStatus;

            } catch (caughtError) {
                const message = caughtError instanceof Error? caughtError.message :"Impossible de compléter l’onboarding.";

            setError(message);
                throw caughtError;
            } finally {
                setIsSubmitting(false);
            }
        },  
        [form],
    );
        // Réinitialise l’onboarding à son état initial.
    const resetOnboarding = useCallback(() => {
        setForm(initialForm);
        setStatus(null);
        setGoalPreview(null);
        setCurrentStep(initialStep);
        setError(null);
    }, []);

    // À la déconnexion (ou si le token expire), on oublie le statut et le
    // formulaire de la session précédente pour ne pas les réutiliser au
    // prochain utilisateur. Abonnement au store plutôt qu'un effet sur le jeton :
    // la réinitialisation suit l'événement, sans rendu supplémentaire.
    useEffect(
        () =>
            useAuthStore.subscribe((state, previous) => {
                if (previous.accessToken !== null && state.accessToken === null) {
                    resetOnboarding();
                }
            }),
        [resetOnboarding],
    );

    // Valeur du contexte à fournir aux composants enfants.
    const value = useMemo(
        () => ({
        form,
        status,
        goalPreview,
        currentStep,
        isLoadingStatus,
        isSubmitting,
        error,

        updateForm,
        setCurrentStep,
        refreshStatus,
        previewGoal,
        completeOnboarding: submitOnboarding,
        resetOnboarding,
        }),
        [
        form,
        status,
        goalPreview,
        currentStep,
        isLoadingStatus,
        isSubmitting,
        error,

        updateForm,
        refreshStatus,
        previewGoal,
        submitOnboarding,
        resetOnboarding,
        ],
    );

    return (
        <OnboardingContext.Provider value={value}>
        {children}
        </OnboardingContext.Provider>
    );
}
