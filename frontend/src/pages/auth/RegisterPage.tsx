
import Card from "../../components/ui/Card";
import Input from "../../components/ui/Input";
import Button from "../../components/ui/Button";
import { useState } from "react";
import { authService } from "../../services/authService";
import { useNavigate } from "react-router-dom";
import { PRIVACY_PATH, TERMS_PATH, TERMS_VERSION } from "../../lib/terms";

export function RegisterPage() {
    const navigate = useNavigate();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [termsAccepted, setTermsAccepted] = useState(false);

    const [error, setError] = useState<string | null>(null);
    const [isSubmitting, setIsSubmitting] = useState(false);

    async function handleSubmit(
        event: React.SubmitEvent<HTMLFormElement>
    ) {
        event.preventDefault();
        setError(null);

        // Validation des champs avant l'envoi du formulaire
        if (!email.trim()) {
            setError("Veuillez saisir une adresse courriel.");
            return;
        }
        if (password.length < 8) {
            setError("Le mot de passe doit contenir au moins 8 caractères.");
            return;
        }
        if (password !== confirmPassword) {
            setError("Les mots de passe ne correspondent pas.");
            return;
        }
        if (!termsAccepted) {
            setError("Veuillez accepter les conditions d'utilisation et la politique de confidentialité.");
            return;
        }
        setIsSubmitting(true);

        try {
            // La version envoyée prouve quel texte a été accepté : l'API refuse une version périmée.
            await authService.register({
                email,
                password,
                terms_accepted: termsAccepted,
                terms_version: TERMS_VERSION,
            });

            // Le compte n'est utilisable qu'après la confirmation de l'adresse.
            navigate("/check-email", {
                replace: true,
                state: { email: email.trim() },
            });
        } catch (registrationError) {
            setError(
                registrationError instanceof Error? registrationError.message: "Impossible de créer le compte. Réessaie plus tard."
            );
        } finally {
            setIsSubmitting(false);
        }
    }

    return (
        <main className="flex min-h-screen w-full items-center justify-center bg-background p-4">
            <Card className="w-full max-w-sm p-6 bg-surface">
                <form className="flex flex-col gap-6" onSubmit={handleSubmit}>

                    <div className="flex flex-col gap-1">
                        <h1>Créer un compte</h1>
                    </div>

                    <Input
                        placeholder="Courriel"
                        type="email"
                        autoComplete="username"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                    />
                    <Input
                        placeholder="Mot de passe"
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

                    {/* Les liens s'ouvrent dans un nouvel onglet : le formulaire reste rempli. */}
                    <label className="flex items-start gap-2 text-left text-sm text-foreground">
                        <input
                            type="checkbox"
                            className="mt-1 accent-primary"
                            checked={termsAccepted}
                            onChange={(event) => setTermsAccepted(event.target.checked)}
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

                    <Button 
                        className="bg-primary text-white font-bold hover:bg-primary-dark mt-4"
                        disabled={isSubmitting}>
                        S'inscrire
                    </Button>

                    <div className="flex justify-center">
                        <p className="text-foreground">
                            Déjà un compte ? <a href="/login" className="text-primary-ink font-bold">Se connecter</a>
                        </p>
                    </div>
                </form>
            </Card>
        </main>
    );
}