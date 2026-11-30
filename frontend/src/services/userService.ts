import axios from "axios";
import { getErrorMessage } from "../api/axios";
import { getUsers } from "../api/generated/endpoints/users/users";
import type { PersonalDataExport } from "../api/generated/personalDataExport";
import { TERMS_VERSION } from "../lib/terms";
import { IncorrectPasswordError } from "./authService";
import type { UserProfileRead } from "../api/generated/userProfileRead";
import type { UserProfileUpdate } from "../api/generated/userProfileUpdate";
import type { UserProfileUpdatedRead } from "../api/generated/userProfileUpdatedRead";
import type { UserRead } from "../api/generated/userRead";

export const userService = {
    // Récupère le compte de l'utilisateur connecté (courriel).
    async getCurrentUser(): Promise<UserRead> {
        try {
            const { readCurrentUserUsersMeGet } = getUsers();
            return await readCurrentUserUsersMeGet();
        } catch (error) {
            throw new Error(
                getErrorMessage(error, "Impossible de charger votre compte."),
                { cause: error }
            );
        }
    },

    // Accepte la version en vigueur des conditions (lib/terms.ts), quand elles ont
    // changé depuis l'inscription. Retourne le compte à jour.
    async acceptTerms(): Promise<UserRead> {
        try {
            const { acceptCurrentTermsUsersMeTermsPost } = getUsers();
            return await acceptCurrentTermsUsersMeTermsPost({
                terms_accepted: true,
                terms_version: TERMS_VERSION,
            });
        } catch (error) {
            throw new Error(
                getErrorMessage(error, "Impossible d'enregistrer votre acceptation. Réessayez plus tard."),
                { cause: error }
            );
        }
    },

    // Télécharge une copie de tous les renseignements du compte, en JSON
    // (droits d'accès et de portabilité de la politique de confidentialité).
    async downloadPersonalData(): Promise<void> {
        let data: PersonalDataExport;
        try {
            const { exportPersonalDataUsersMeExportGet } = getUsers();
            data = await exportPersonalDataUsersMeExportGet();
        } catch (error) {
            throw new Error(
                getErrorMessage(error, "Impossible de préparer la copie de vos données. Réessayez plus tard."),
                { cause: error }
            );
        }
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `betterself-mes-donnees-${new Date().toISOString().slice(0, 10)}.json`;
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(url);
    },

    // Supprime le compte et toutes ses données. Le mot de passe est exigé.
    // Lève IncorrectPasswordError si le mot de passe est refusé (403).
    async deleteAccount(password: string): Promise<void> {
        try {
            const { deleteCurrentUserUsersMeDelete } = getUsers();
            await deleteCurrentUserUsersMeDelete({ password });
        } catch (error) {
            if (axios.isAxiosError(error) && error.response?.status === 403) {
                throw new IncorrectPasswordError(
                    getErrorMessage(error, "Le mot de passe est incorrect."),
                    { cause: error },
                );
            }
            throw new Error(
                getErrorMessage(error, "Impossible de supprimer le compte. Réessayez plus tard."),
                { cause: error }
            );
        }
    },

    // Récupère le profil de l'utilisateur connecté (prénom, taille, etc.).
    async getProfile(): Promise<UserProfileRead> {
        try {
            const { getCurrentUserProfileUsersMeProfileGet } = getUsers();
            return await getCurrentUserProfileUsersMeProfileGet();
        } catch (error) {
            throw new Error(
                getErrorMessage(error, "Impossible de charger votre profil."),
                { cause: error }
            );
        }
    },

    // Met à jour le profil de l'utilisateur connecté (PUT : tous les champs sont envoyés).
    // La réponse inclut `target_update` : le résultat du recalcul automatique de la cible.
    async updateProfile(payload: UserProfileUpdate): Promise<UserProfileUpdatedRead> {
        try {
            const { createOrUpdateCurrentUserProfileUsersMeProfilePut } = getUsers();
            return await createOrUpdateCurrentUserProfileUsersMeProfilePut(payload);
        } catch (error) {
            throw new Error(
                getErrorMessage(error, "Impossible d’enregistrer votre profil."),
                { cause: error }
            );
        }
    },
};
