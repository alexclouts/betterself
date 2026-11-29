import { useState } from "react";
import { Outlet, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import { formatLongDate } from "../lib/date";
import { queryKeys } from "../lib/queryClient";
import { PRIVACY_PATH, TERMS_EFFECTIVE_DATE, TERMS_PATH, TERMS_VERSION } from "../lib/terms";
import { authService } from "../services/authService";
import { userService } from "../services/userService";

/*
 * Nouvelle version des conditions d'utilisation (conditions, « Modifications ») :
 * tant que la personne n'a pas accepté la version en vigueur, l'application lui
 * demande de le faire avant de continuer. Elle peut aussi se déconnecter.
 *
 * Si le compte ne peut pas être chargé (panne réseau), l'application reste
 * accessible : la question sera posée au prochain chargement réussi.
 */
export function TermsGuard() {
  const userQuery = useQuery({
    queryKey: queryKeys.currentUser,
    queryFn: () => userService.getCurrentUser(),
  });

  if (userQuery.isPending) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <p>Chargement…</p>
      </div>
    );
  }

  if (userQuery.data && !userQuery.data.terms_up_to_date) {
    return <TermsUpdatePrompt />;
  }

  return <Outlet />;
}

function TermsUpdatePrompt() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [accepted, setAccepted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accepted) {
      setError("Veuillez accepter les conditions d'utilisation et la politique de confidentialité.");
      return;
    }
    setIsSubmitting(true);
    setError(null);
    try {
      const user = await userService.acceptTerms();
      queryClient.setQueryData(queryKeys.currentUser, user);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible d'enregistrer votre acceptation.");
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleLogout() {
    authService.logout();
    navigate("/login", { replace: true });
  }

  return (
    <main className="flex min-h-screen w-full items-center justify-center bg-background p-4">
      <Card className="w-full max-w-sm bg-surface p-6 text-left">
        <form className="flex flex-col gap-4" onSubmit={handleSubmit}>
          <h1 className="mt-0">Nouvelles conditions</h1>
          <p>
            Les conditions d'utilisation et la politique de confidentialité ont changé
            (version {TERMS_VERSION}, en vigueur le {formatLongDate(TERMS_EFFECTIVE_DATE)}).
            Lisez-les, puis acceptez-les pour continuer à utiliser BetterSelf.
          </p>

          {/* Les liens s'ouvrent dans un nouvel onglet : la case reste cochée. */}
          <label className="flex items-start gap-2 text-sm text-foreground">
            <input
              type="checkbox"
              className="mt-1 accent-primary"
              checked={accepted}
              onChange={(event) => setAccepted(event.target.checked)}
            />
            <span>
              J'accepte les{" "}
              <a href={TERMS_PATH} target="_blank" rel="noopener noreferrer" className="font-bold text-primary-ink underline">
                conditions d'utilisation
              </a>{" "}
              et la{" "}
              <a href={PRIVACY_PATH} target="_blank" rel="noopener noreferrer" className="font-bold text-primary-ink underline">
                politique de confidentialité
              </a>
              .
            </span>
          </label>

          {error && (
            <p className="text-sm text-danger" role="alert">
              {error}
            </p>
          )}

          <Button type="submit" className="font-bold" disabled={isSubmitting}>
            {isSubmitting ? "Enregistrement…" : "Continuer"}
          </Button>

          <p className="text-sm">
            Si vous refusez, vous pouvez vous déconnecter ou demander la suppression de votre
            compte au responsable de la protection des renseignements personnels (voir la
            politique de confidentialité).
          </p>
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-full py-2 font-bold text-secondary-ink hover:text-secondary-ink-hover"
          >
            Se déconnecter
          </button>
        </form>
      </Card>
    </main>
  );
}
