// src/lib/terms.ts

/*
 * Version des conditions d'utilisation et de la politique de confidentialité.
 *
 * L'inscription envoie cette version, et l'API refuse toute autre valeur que la
 * sienne (backend/src/betterself/core/terms.py). À chaque modification du texte
 * (pages/legal/TermsPage.tsx), changer la version ici et dans le backend, ainsi
 * que la date d'entrée en vigueur.
 */
export const TERMS_VERSION = "1.0";

// Date d'entrée en vigueur de cette version (AAAA-MM-JJ).
export const TERMS_EFFECTIVE_DATE = "2026-11-29";

// Adresse de la page des conditions, et ancre de la politique de confidentialité.
export const TERMS_PATH = "/conditions";
export const PRIVACY_PATH = "/conditions#confidentialite";

// Âge minimal pour utiliser BetterSelf (voir TermsPage) : même valeur que MIN_AGE dans
// backend/src/betterself/core/terms.py. Seule l'année de naissance est connue.
export const MIN_AGE = 14;

// Année de naissance la plus récente acceptée.
export function maxBirthYear(): number {
  return new Date().getFullYear() - MIN_AGE;
}
