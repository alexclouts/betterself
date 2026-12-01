import { create } from "zustand";

/*
 * Installation de BetterSelf comme application (PWA) sur l'écran d'accueil.
 *
 * Chrome, Edge et Samsung Internet (Android, ordinateur) émettent l'événement
 * « beforeinstallprompt » quand l'application peut être installée : on le garde
 * pour ouvrir la fenêtre d'installation au clic d'un bouton. L'événement peut
 * survenir avant l'affichage de la page : ce module est importé dès main.tsx.
 *
 * Safari (iPhone, iPad) n'a pas cet événement : l'installation se fait à la main,
 * par le bouton Partager, puis « Sur l'écran d'accueil ».
 */

// Pas encore dans les types du DOM de TypeScript.
type BeforeInstallPromptEvent = Event & {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
};

type InstallState = {
  promptEvent: BeforeInstallPromptEvent | null;
  installed: boolean;
  install: () => Promise<void>;
};

// Ouverte depuis l'icône de l'écran d'accueil, l'application n'a pas de barre d'adresse.
function isStandalone(): boolean {
  return (
    window.matchMedia("(display-mode: standalone)").matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  );
}

export function isIos(): boolean {
  const { userAgent, maxTouchPoints } = navigator;
  // Les iPad récents se présentent comme un Mac : on les reconnaît à l'écran tactile.
  return /iPad|iPhone|iPod/.test(userAgent) || (/Macintosh/.test(userAgent) && maxTouchPoints > 1);
}

export const useInstallStore = create<InstallState>((set, get) => ({
  promptEvent: null,
  installed: isStandalone(),
  install: async () => {
    const event = get().promptEvent;
    if (!event) return;
    await event.prompt();
    const { outcome } = await event.userChoice;
    // L'événement ne sert qu'une fois; le navigateur en émettra un autre au besoin.
    set({ promptEvent: null, installed: outcome === "accepted" });
  },
}));

window.addEventListener("beforeinstallprompt", (event) => {
  // Empêche la bannière automatique du navigateur : l'installation part du bouton.
  event.preventDefault();
  useInstallStore.setState({ promptEvent: event as BeforeInstallPromptEvent });
});

window.addEventListener("appinstalled", () => {
  useInstallStore.setState({ promptEvent: null, installed: true });
});
