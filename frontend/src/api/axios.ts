import axios, { type AxiosRequestConfig, type InternalAxiosRequestConfig } from "axios";
import { getAccessToken } from "../lib/auth";
import { useAuthStore } from "../stores/authStore";

// Type représentant le détail d'une erreur renvoyée par l'API.
type ApiErrorDetail = {
  detail?: string | Array<{ msg?: string }>;
};

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  // Envoie le cookie HttpOnly du jeton de rafraîchissement (et reçoit le nouveau).
  withCredentials: true,
});

// Intercepteur pour ajouter le token d'accès aux requêtes sortantes.
api.interceptors.request.use((config) => {
  const token = getAccessToken();

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

/*
 * Rafraîchissement de la session.
 *
 * Le jeton d'accès expire vite (15 min). Le cookie HttpOnly du jeton de
 * rafraîchissement en obtient un nouveau auprès de /auth/refresh, sans redemander
 * le mot de passe. Les requêtes qui échouent en même temps attendent toutes le
 * même rafraîchissement : un seul appel part à la fois.
 */
let refreshInFlight: Promise<string> | null = null;

// Erreur levée quand le serveur refuse de continuer la session (401 sur /auth/refresh).
class SessionExpiredError extends Error {}

function refreshAccessToken(): Promise<string> {
  if (!refreshInFlight) {
    // Instance axios de base : ses erreurs ne repassent pas par l'intercepteur ci-dessous.
    refreshInFlight = axios
      .post<{ access_token: string }>("/auth/refresh", null, {
        baseURL: api.defaults.baseURL,
        withCredentials: true,
      })
      .then((response) => {
        useAuthStore.getState().updateAccessToken(response.data.access_token);
        return response.data.access_token;
      })
      .catch((error) => {
        if (axios.isAxiosError(error) && error.response?.status === 401) {
          throw new SessionExpiredError();
        }
        throw error;
      })
      .finally(() => {
        refreshInFlight = null;
      });
  }
  return refreshInFlight;
}

type RetriableRequest = InternalAxiosRequestConfig & { _retried?: boolean };

// Intercepteur de réponse : un 401 sur une requête authentifiée signifie que le
// jeton d'accès est expiré ou révoqué. On le rafraîchit une fois, puis on relance
// la requête. Si le serveur refuse la session, on vide l'authentification, ce qui
// renvoie vers /login via ProtectedRoute. Une panne réseau pendant le rafraîchissement
// ne déconnecte pas : la requête échoue simplement, et la suivante réessaiera.
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const request = error.config as RetriableRequest | undefined;
    const isAuthRoute = request?.url?.startsWith("/auth/") ?? false;

    if (
      axios.isAxiosError(error) &&
      error.response?.status === 401 &&
      request?.headers?.Authorization &&
      !isAuthRoute &&
      !request._retried
    ) {
      request._retried = true;
      try {
        const token = await refreshAccessToken();
        request.headers.Authorization = `Bearer ${token}`;
        return api(request);
      } catch (refreshError) {
        if (refreshError instanceof SessionExpiredError) {
          useAuthStore.getState().clearAuth();
        }
      }
    }
    return Promise.reject(error);
  },
);


// Fonction attendue par Orval : retourne directement les données.
export const customInstance = <T>(
  config: AxiosRequestConfig,
  options?: AxiosRequestConfig
): Promise<T> => {
  return api({
    ...config,
    ...options,
  }).then((response) => response.data as T);
};


/**
 * Récupère le message d'erreur à partir d'une erreur Axios.
 * @param error L'erreur à analyser.
 * @param fallback Message par défaut si aucun détail n'est disponible.
 * @returns Le message d'erreur.
 */
export function getErrorMessage(
  error: unknown,
  fallback: string
): string {
  if (axios.isAxiosError<ApiErrorDetail>(error)) {
    // Une erreur serveur (5xx) peut décrire l'état interne du backend : on ne
    // montre que le message de repli, même si le backend a oublié de la masquer.
    if ((error.response?.status ?? 0) >= 500) {
      return fallback;
    }

    const detail = error.response?.data?.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (Array.isArray(detail)) {
      const firstMessage = detail[0]?.msg;

      if (firstMessage) {
        // Pydantic préfixe les erreurs des validateurs personnalisés par « Value error, ».
        return firstMessage.replace(/^Value error,\s*/, "");
      }
    }
  }
  return fallback;
}