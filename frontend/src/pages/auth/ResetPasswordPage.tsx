import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import Card from "../../components/ui/Card";
import Input from "../../components/ui/Input";
import Button from "../../components/ui/Button";
import { authService } from "../../services/authService";
import { useAuthStore } from "../../stores/authStore";
import { useOnboarding } from "../../context/OnboardingContext";

const INVALID_LINK_MESSAGE = "Ce lien de réinitialisation est invalide ou expiré.";

/*
 * Page ouverte depuis le lien reçu par courriel (/reset-password?token=...).
 * L'utilisateur choisit un nouveau mot de passe, puis il est connecté directement.
 * Les autres sessions ouvertes sur le compte sont fermées par le backend.
 */
export function ResetPasswordPage() {
    const [searchParams] = useSearchParams();
    const token = searchParams.get("token");

    const navigate = useNavigate();
    const setAuth = useAuthStore((state) => state.setAuth);
    const { refreshStatus } = useOnboarding();

    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [passwordError, setPasswordError] = useState<string | null>(null);
    const [linkError, setLinkError] = useState<string | null>(token ? null : INVALID_LINK_MESSAGE);
    const [isSubmitting, setIsSubmitting] = useState(false);

    async function handleSubmit(event: React.SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        if (!token) return;
        setPasswordError(null);

        // Mêmes règles qu'à l'inscription
        if (password.length < 8) {
            setPasswordError("Le mot de passe doit contenir au moins 8 caractères.");
            return;
        }
        if (password !== confirmPassword) {
            setPasswordError("Les mots de passe ne correspondent pas.");
            return;
        }
        setIsSubmitting(true);

        try {
            const response = await authService.resetPassword(token, password);
            setAuth(response.access_token);

            try {
                const onboardingStatus = await refreshStatus();
                navigate(onboardingStatus.is_complete ? "/" : "/onboarding", { replace: true });
            } catch {
                // Le mot de passe est changé et l'utilisateur connecté : l'accueil refera la vérification.
                navigate("/", { replace: true });
            }
        } catch (error) {
            setLinkError(error instanceof Error ? error.message : INVALID_LINK_MESSAGE);
        } finally {
            setIsSubmitting(false);
        }
    }

    return (
        <main className="flex min-h-screen w-full items-center justify-center bg-background p-4">
            <Card className="w-full max-w-sm p-6 bg-surface">
                {linkError ? (
                    <div className="flex flex-col gap-6">
                        <h1>Lien invalide</h1>
                        <p className="text-sm text-danger" role="alert">{linkError}</p>
                        <p className="text-foreground">
                            Le lien a peut-être expiré ou déjà été utilisé. Seul le dernier lien
                            reçu fonctionne, pendant une heure.
                        </p>
                        <div className="flex flex-col items-center gap-3">
                            <a href="/forgot-password" className="text-primary-ink font-bold">Recevoir un nouveau lien</a>
                            <a href="/login" className="text-primary-ink font-bold">Se connecter</a>
                        </div>
                    </div>
                ) : (
                    <form className="flex flex-col gap-6" onSubmit={handleSubmit}>
                        <h1>Nouveau mot de passe</h1>
                        <p className="text-foreground">
                            Choisissez un nouveau mot de passe d'au moins 8 caractères.
                        </p>

                        <Input
                            placeholder="Nouveau mot de passe"
                            type="password"
                            autoComplete="new-password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                        />
                        <Input
                            placeholder="Confirmer le mot de passe"
                            type="password"
                            autoComplete="new-password"
                            value={confirmPassword}
                            onChange={(e) => setConfirmPassword(e.target.value)}
                        />

                        {passwordError && (
                            <p className="text-sm text-danger" role="alert">{passwordError}</p>
                        )}

                        <Button
                            className="font-bold mt-4 disabled:opacity-50"
                            disabled={isSubmitting || !password || !confirmPassword}
                        >
                            Changer mon mot de passe
                        </Button>
                    </form>
                )}
            </Card>
        </main>
    );
}
