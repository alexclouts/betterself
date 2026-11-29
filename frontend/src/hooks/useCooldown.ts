import { useEffect, useState } from "react";

// Compte à rebours en secondes, par exemple pour empêcher de redemander un courriel trop tôt.
// Retourne les secondes restantes et une fonction pour relancer le délai.
export function useCooldown(seconds: number, startActive = false) {
    const [secondsLeft, setSecondsLeft] = useState(startActive ? seconds : 0);

    useEffect(() => {
        if (secondsLeft <= 0) return;
        const timer = setTimeout(() => setSecondsLeft((left) => left - 1), 1000);
        return () => clearTimeout(timer);
    }, [secondsLeft]);

    return { secondsLeft, start: () => setSecondsLeft(seconds) };
}
