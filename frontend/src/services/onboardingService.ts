import { getOnboarding } from "../api/generated/endpoints/onboarding/onboarding";

import { getErrorMessage } from "../api/axios";

import type { OnboardingCreate } from "../api/generated/onboardingCreate";
import type { OnboardingStatusRead } from "../api/generated/onboardingStatusRead";
import type { GoalPreviewRead } from "../api/generated/goalPreviewRead";

export const onboardingService = {
  // Récupère le statut actuel de l’onboarding.
  async getOnboardingStatus(): Promise<OnboardingStatusRead> {
    try {
          const { getOnboardingStatusOnboardingStatusGet } = getOnboarding();
          const response = await getOnboardingStatusOnboardingStatusGet();
      return response;
    } catch (error) {
      throw new Error(
        getErrorMessage(
          error,
          "Impossible de récupérer l’état de l’onboarding.",
        ),
        { cause: error },
      );
    }
  },

  // Récupère un aperçu de l’objectif basé sur les informations de l’onboarding.
  async getGoalPreview(
    payload: OnboardingCreate,
  ): Promise<GoalPreviewRead> {
    try {
      const { previewGoalOnboardingPreviewPost } = getOnboarding();
      const response = await previewGoalOnboardingPreviewPost(payload);
      return response;
    } catch (error) {
      throw new Error(
        getErrorMessage(
          error,
          "Impossible de calculer l’aperçu de votre objectif.",
        ),
        { cause: error },
      );
    }
  },

  // Envoie les informations de l’onboarding pour le compléter.
  async completeOnboarding(
    payload: OnboardingCreate,
  ): Promise<OnboardingStatusRead> {
    try {
      const { completeOnboardingOnboardingPost } = getOnboarding();
      const response = await completeOnboardingOnboardingPost(payload);
      return response;

    } catch (error) {
      throw new Error(
          getErrorMessage(  
              error,
              "Impossible de compléter l’onboarding.",
          ),
          { cause: error },
      );
    }
  }


};


