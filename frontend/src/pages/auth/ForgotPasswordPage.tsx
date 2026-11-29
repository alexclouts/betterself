import { useState } from "react";
import { useLocation } from "react-router-dom";
import Card from "../../components/ui/Card";
import Input from "../../components/ui/Input";
import Button from "../../components/ui/Button";
import { authService } from "../../services/authService";
import { useCooldown } from "../../hooks/useCooldown";

// Même délai que password_reset_resend_seconds côté backend : un envoi plus tôt
// ne partirait pas, on évite donc de laisser croire qu'un courriel est parti.
const COOLDOWN_SECONDS = 60;

/*
 * Demande d'un lien de réinitialisation du mot de passe.
 * L'API répond la même chose que l'adresse ait un compte ou non : la page
 * affiche donc toujours le même message après l'envoi.
 * L'adresse peut arriver de la page de connexion par l'état de navigation.
 */
export function ForgotPasswordPage() {
    const location = useLocation();
    const initialEmail = (location.state as { email?: string } | null)?.email ?? "";

    const [email, setEmail] = useState(initialEmail);
    // Adresse à laquelle le dernier lien a été demandé.
    const [sentTo, setSentTo] = useState<string | null>(null);
    const [error, setError] = useState<string | null>(null);
    const [isSubmitting, setIsSubmitting] = useState(false);
    const { secondsLeft, start: startCooldown } = useCooldown(COOLDOWN_SECONDS);

    async function send(address: string) {
        setError(null);
        setIsSubmitting(true);
        try {
            await authService.forgotPassword(address);
            setSentTo(address);
            startCooldown();
        } catch (sendError) {
            setError(sendError instanceof Error ? sendError.message : "Impossible d'envoyer le courriel.");
        } finally {
            setIsSubmitting(false);
        }
    }

    function handleSubmit(event: React.SubmitEvent<HTMLFormElement>) {
        event.preventDefault();
        const address = email.trim();
        if (!address) {
            setError("Veuillez saisir une adresse courriel.");
            return;
        }
        send(address);
    }

    return (
        <main className="flex min-h-screen items-center justify-center bg-background p-4">
            <Card className="w-full max-w-sm px-12 bg-surface">
                {sentTo ? (
                    <div className="flex flex-col gap-6">
                        <h1>Vérifiez vos courriels</h1>
                        <p className="text-foreground">
                            Si un compte existe pour <strong>{sentTo}</strong>, un lien pour choisir
                            un nouveau mot de passe vient d'y être envoyé. Il est valide pendant une heure.
                        </p>
                        <p className="text-sm text-muted">
                            Rien reçu? Vérifiez vos courriels indésirables, ou demandez un nouveau lien.
                        </p>

                        {error && (
                            <p className="text-sm text-danger" role="alert">{error}</p>
                        )}

                        <Button
                            type="button"
                            variant="ghost"
                            className="font-bold disabled:opacity-50"
                            disabled={isSubmitting || secondsLeft > 0}
                            onClick={() => send(sentTo)}
                        >
                            {secondsLeft > 0 ? `Renvoyer le lien (${secondsLeft} s)` : "Renvoyer le lien"}
                        </Button>

                        <div className="flex flex-col items-center gap-3">
                            <button
                                type="button"
                                className="text-primary-ink font-bold"
                                onClick={() => { setSentTo(null); setError(null); }}
                            >
                                Utiliser une autre adresse
                            </button>
                            <a href="/login" className="text-primary-ink font-bold">Retour à la connexion</a>
                        </div>
                    </div>
                ) : (
                    <form className="flex flex-col gap-6" onSubmit={handleSubmit}>
                        <h1>Mot de passe oublié</h1>
                        <p className="text-foreground">
                            Entrez l'adresse courriel de votre compte. Nous vous enverrons un lien
                            pour choisir un nouveau mot de passe.
                        </p>

                        <Input
                            placeholder="Courriel"
                            type="email"
                            autoComplete="username"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                        />

                        {error && (
                            <p className="text-sm text-danger" role="alert">{error}</p>
                        )}

                        <Button
                            className="font-bold mt-4 disabled:opacity-50"
                            disabled={isSubmitting}
                        >
                            Envoyer le lien
                        </Button>

                        <div className="flex justify-center">
                            <a href="/login" className="text-primary-ink font-bold">Retour à la connexion</a>
                        </div>
                    </form>
                )}
            </Card>
        </main>
    );
}
