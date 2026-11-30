import { createContext, useContext } from "react";

import type { OnboardingStatusRead } from "../api/generated/onboardingStatusRead";
import type { GoalPreviewRead } from "../api/generated/goalPreviewRead";
import type { OnboardingFormState, OnboardingStep } from "./OnboardingContext";

/*
 * Contexte et hook de l'onboarding. Le fournisseur (OnboardingProvider) est dans
 * OnboardingContext.tsx : un fichier de composants ne doit exporter que des composants,
 * sinon le rechargement à chaud (Fast Refresh) de Vite ne fonctionne plus.
 */

export type OnboardingContextValue = {
    form: OnboardingFormState;
    status: OnboardingStatusRead | null;
    goalPreview: GoalPreviewRead | null;
    currentStep: OnboardingStep;
    isLoadingStatus: boolean;
    isSubmitting: boolean;
    error: string | null;

    updateForm: (
        patch: Partial<OnboardingFormState>,
    ) => void;

    setCurrentStep: (step: OnboardingStep) => void;
    refreshStatus: () => Promise<OnboardingStatusRead>;
    previewGoal: () => Promise<GoalPreviewRead>;
    completeOnboarding: () => Promise<OnboardingStatusRead>;
    resetOnboarding: () => void;
};

export const OnboardingContext = createContext<OnboardingContextValue | null>(
  null,
);

// Hook personnalisé pour accéder au contexte de l’onboarding.
export function useOnboarding() {
    const context = useContext(OnboardingContext);

    if (!context) {
        throw new Error(
        "useOnboarding doit être utilisé dans un OnboardingProvider.",
        );
    }

    return context;
}
