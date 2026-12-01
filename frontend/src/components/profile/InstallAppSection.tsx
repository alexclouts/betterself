import Button from "../ui/Button";
import Card from "../ui/Card";
import { isIos, useInstallStore } from "../../stores/installStore";

/*
 * « Installer l'application » : ajoute BetterSelf à l'écran d'accueil du téléphone.
 * Masqué quand l'application est déjà ouverte depuis l'écran d'accueil.
 */
export function InstallAppSection() {
  const promptEvent = useInstallStore((state) => state.promptEvent);
  const installed = useInstallStore((state) => state.installed);
  const install = useInstallStore((state) => state.install);

  if (installed) return null;

  return (
    <section className="mt-8 text-left">
      <h2>Installer l’application</h2>

      <Card className="mt-2 w-full bg-surface">
        <p className="text-sm text-foreground">
          Ajoutez BetterSelf à votre écran d’accueil : l’application s’ouvre en plein écran,
          comme une application téléchargée.
        </p>

        {promptEvent ? (
          <Button type="button" onClick={() => void install()} className="mt-4 w-full font-bold">
            Installer BetterSelf
          </Button>
        ) : isIos() ? (
          <ol className="mt-3 list-decimal space-y-1 pl-5 text-sm text-foreground">
            <li>Dans Safari, touchez le bouton <strong>Partager</strong> (le carré avec une flèche vers le haut).</li>
            <li>Choisissez <strong>Sur l’écran d’accueil</strong>, puis <strong>Ajouter</strong>.</li>
          </ol>
        ) : (
          <p className="mt-3 text-sm text-foreground">
            Ouvrez le menu de votre navigateur, puis choisissez <strong>Installer l’application</strong> ou{" "}
            <strong>Ajouter à l’écran d’accueil</strong>.
          </p>
        )}
      </Card>
    </section>
  );
}
