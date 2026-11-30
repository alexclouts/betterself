import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Button from "../ui/Button";
import Card from "../ui/Card";
import { ConfirmDialog } from "../ui/ConfirmDialog";
import PasswordInput from "../ui/PasswordInput";
import { PRIVACY_PATH } from "../../lib/terms";
import { IncorrectPasswordError } from "../../services/authService";
import { userService } from "../../services/userService";
import { useAuthStore } from "../../stores/authStore";
import { useToastStore } from "../../stores/toastStore";

/*
 * « Mes données » (politique de confidentialité, « Vos droits ») :
 *   - copie de tous les renseignements du compte, en JSON (accès et portabilité);
 *   - suppression du compte (retrait du consentement), avec le mot de passe et une
 *     confirmation.
 */
export function AccountDataSection() {
  const navigate = useNavigate();

  const [isExporting, setIsExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  // Formulaire de suppression : affiché seulement à la demande.
  const [isDeleteOpen, setIsDeleteOpen] = useState(false);
  const [password, setPassword] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  async function handleExport() {
    setIsExporting(true);
    setExportError(null);
    try {
      await userService.downloadPersonalData();
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Impossible de préparer la copie de vos données.");
    } finally {
      setIsExporting(false);
    }
  }

  function closeDeleteForm() {
    setIsDeleteOpen(false);
    setPassword("");
    setDeleteError(null);
  }

  function handleDeleteSubmit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!password) {
      setDeleteError("Entrez votre mot de passe pour confirmer.");
      return;
    }
    setDeleteError(null);
    setConfirmOpen(true);
  }

  async function handleConfirmDelete() {
    setConfirmOpen(false);
    setIsDeleting(true);
    setDeleteError(null);
    try {
      await userService.deleteAccount(password);
      // Le compte n'existe plus : on oublie la session et le cache de cet appareil.
      useAuthStore.getState().clearAuth();
      useToastStore.getState().showToast("Votre compte et vos données ont été supprimés.");
      navigate("/login", { replace: true });
    } catch (err) {
      // Mot de passe refusé (IncorrectPasswordError) ou autre erreur : message déjà prêt à afficher.
      setDeleteError(err instanceof Error ? err.message : "Impossible de supprimer le compte.");
      if (err instanceof IncorrectPasswordError) setPassword("");
      setIsDeleting(false);
    }
  }

  return (
    <section className="mt-8 text-left">
      <h2>Mes données</h2>

      {/* Une seule carte : la mise en garde sur la suppression n'apparaît qu'à la demande. */}
      <Card className="mt-2 w-full bg-surface">
        <p className="text-sm text-foreground">Téléchargez une copie de tous les renseignements associés à votre compte.</p>
        {exportError && (
          <p className="mt-2 text-sm text-danger" role="alert">{exportError}</p>
        )}
        <Button
          type="button"
          variant="secondary"
          className="mt-5 w-full font-bold"
          onClick={handleExport}
          disabled={isExporting}
        >
          {isExporting ? "Préparation…" : "Télécharger mes données"}
        </Button>

        {!isDeleteOpen ? (
          // Lien discret, dans le style de « Mot de passe oublié ? » : une action rare.
          <div className="mt-6 flex justify-center">
            <button
              type="button"
              className="font-bold text-danger"
              onClick={() => setIsDeleteOpen(true)}
            >
              Supprimer mon compte
            </button>
          </div>
        ) : (
          <form onSubmit={handleDeleteSubmit} className="mt-6 flex flex-col gap-3 border-t border-border pt-4" noValidate>
            <p className="text-sm text-foreground">
              Supprimer votre compte efface définitivement votre profil, votre objectif, vos
              cibles, vos pesées, votre journal et vos recettes. Les aliments que vous avez
              créés restent dans la liste commune, sans lien avec vous.{" "}
              {/* Lien ordinaire : le routeur ne fait pas défiler jusqu'à l'ancre. */}
              <a href={PRIVACY_PATH} target="_blank" rel="noopener noreferrer" className="font-bold text-primary-ink underline">
                En savoir plus
              </a>
            </p>
            <p className="text-sm text-foreground">
              Cette action est irréversible. Pensez à télécharger vos données avant. Entrez
              votre mot de passe pour confirmer.
            </p>
            <label className="block">
              <span className="text-sm font-medium">Mot de passe</span>
              <PasswordInput
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                className="mt-1"
                aria-invalid={deleteError !== null}
              />
            </label>
            {deleteError && (
              <p className="text-sm text-danger" role="alert">{deleteError}</p>
            )}
            <div className="grid grid-cols-2 gap-2">
              <Button type="button" variant="primary" onClick={closeDeleteForm} disabled={isDeleting}>
                Annuler
              </Button>
              <Button type="submit" variant="danger" className="font-bold" disabled={isDeleting}>
                {isDeleting ? "Suppression…" : "Supprimer"}
              </Button>
            </div>
          </form>
        )}
      </Card>

      <ConfirmDialog
        open={confirmOpen}
        title="Supprimer votre compte ?"
        message="Votre compte et toutes vos données seront supprimés définitivement. Cette action ne peut pas être annulée."
        confirmLabel="Supprimer"
        cancelLabel="Annuler"
        onConfirm={() => void handleConfirmDelete()}
        onCancel={() => setConfirmOpen(false)}
      />
    </section>
  );
}
