import type { GoalPace } from "../api/generated/goalPace";
import { HeightUnit } from "../api/generated/heightUnit";
import { WeightUnit } from "../api/generated/weightUnit";

/*
 * Unités préférées pour le poids (kg ou lb) et la taille (cm ou pieds et pouces).
 * L'API reçoit et retourne toujours des kg et des cm : la conversion se fait ici,
 * à la saisie et à l'affichage.
 */

export { HeightUnit, WeightUnit };

const LB_PER_KG = 1 / 0.45359237;
const CM_PER_INCH = 2.54;
const INCHES_PER_FOOT = 12;

export const WEIGHT_UNIT_OPTIONS = [
  { value: WeightUnit.kg, label: "kg" },
  { value: WeightUnit.lbs, label: "lbs" },
] as const;

export const HEIGHT_UNIT_OPTIONS = [
  { value: HeightUnit.cm, label: "cm" },
  { value: HeightUnit.ft_in, label: "pi/po" },
] as const;

export const WEIGHT_UNIT_LABELS: Record<WeightUnit, string> = {
  [WeightUnit.kg]: "kilogrammes",
  [WeightUnit.lbs]: "livres",
};

// Symbole affiché : « lb » en français, même si l'API transmet « lbs ».
export const WEIGHT_UNIT_SYMBOLS: Record<WeightUnit, string> = {
  [WeightUnit.kg]: "kg",
  [WeightUnit.lbs]: "lb",
};

export const HEIGHT_UNIT_LABELS: Record<HeightUnit, string> = {
  cm: "centimètres",
  ft_in: "pieds et pouces",
};

/*
 * Unité préférée, ramenée à une option connue : kg et cm si la valeur manque ou
 * n'est pas reconnue (profil antérieur à la préférence, cache périmé…).
 * Un sélecteur a ainsi toujours une option choisie.
 */
export function toWeightUnit(value: string | null | undefined): WeightUnit {
  return WEIGHT_UNIT_OPTIONS.find((option) => option.value === value)?.value ?? WeightUnit.kg;
}

export function toHeightUnit(value: string | null | undefined): HeightUnit {
  return HEIGHT_UNIT_OPTIONS.find((option) => option.value === value)?.value ?? HeightUnit.cm;
}

// Mêmes bornes que le backend (OnboardingCreate).
export const MIN_WEIGHT_KG = 30;
export const MAX_WEIGHT_KG = 300;

// Accepte la virgule comme séparateur décimal ; NaN si vide ou invalide.
export function parseDecimal(value: string): number {
  if (value.trim() === "") return NaN;
  return Number(value.replace(",", "."));
}

function round(value: number, decimals: number): number {
  const factor = 10 ** decimals;
  return Math.round(value * factor) / factor;
}

// ── Poids ────────────────────────────────────────────────────────────────

// Poids saisi dans l'unité choisie, ramené en kg (deux décimales, comme l'API).
export function toKilograms(value: number, unit: WeightUnit): number {
  return round(unit === WeightUnit.lbs ? value / LB_PER_KG : value, 2);
}

// Poids en kg exprimé dans l'unité choisie.
export function fromKilograms(kg: number, unit: WeightUnit): number {
  return unit === WeightUnit.lbs ? kg * LB_PER_KG : kg;
}

// « 72,5 kg » ou « 159,8 lb ».
export function formatWeight(kg: number, unit: WeightUnit, maximumFractionDigits = 1): string {
  const value = fromKilograms(kg, unit).toLocaleString("fr-CA", { maximumFractionDigits });
  return `${value} ${WEIGHT_UNIT_SYMBOLS[unit]}`;
}

// Décimales affichées : deux en kg (précision de l'API), une en lb (saisie au dixième).
export function weightDecimals(unit: WeightUnit): number {
  return unit === WeightUnit.kg ? 2 : 1;
}

// Écart de poids : « +0,4 kg », « −1,2 lb », ou "" s'il est nul au dixième près.
export function formatWeightDelta(deltaKg: number, unit: WeightUnit): string {
  const rounded = round(fromKilograms(deltaKg, unit), 1);
  if (rounded === 0) return "";
  const sign = rounded > 0 ? "+" : "−";
  return `${sign}${Math.abs(rounded).toLocaleString("fr-CA", { minimumFractionDigits: 1 })} ${WEIGHT_UNIT_SYMBOLS[unit]}`;
}

// Poids en kg prêt à mettre dans un champ de saisie (« 72,45 » ou « 159,7 »).
export function weightToText(kg: number, unit: WeightUnit): string {
  return String(round(fromKilograms(kg, unit), weightDecimals(unit))).replace(".", ",");
}

// Valeur saisie convertie d'une unité à l'autre (une décimale), ou laissée telle quelle si invalide.
export function convertWeightText(value: string, from: WeightUnit, to: WeightUnit): string {
  const number = parseDecimal(value);
  if (from === to || !Number.isFinite(number)) return value;
  return String(round(fromKilograms(toKilograms(number, from), to), 1));
}

// Bornes de saisie du poids dans l'unité choisie.
export function weightBounds(unit: WeightUnit): { min: number; max: number } {
  return {
    min: Math.ceil(fromKilograms(MIN_WEIGHT_KG, unit)),
    max: Math.floor(fromKilograms(MAX_WEIGHT_KG, unit)),
  };
}

// ── Taille ───────────────────────────────────────────────────────────────

// Champs de saisie de la taille : en cm, ou en pieds et pouces.
export type HeightFields = {
  heightCm: string;
  heightFeet: string;
  heightInches: string;
};

export function cmToFeetInches(cm: number): { feet: number; inches: number } {
  const totalInches = Math.round(cm / CM_PER_INCH);
  return {
    feet: Math.floor(totalInches / INCHES_PER_FOOT),
    inches: totalInches % INCHES_PER_FOOT,
  };
}

export function feetInchesToCm(feet: number, inches: number): number {
  return (feet * INCHES_PER_FOOT + inches) * CM_PER_INCH;
}

// Taille saisie, en cm ; NaN si les champs sont vides ou invalides.
export function heightFieldsToCm(unit: HeightUnit, fields: HeightFields): number {
  if (unit === HeightUnit.cm) return parseDecimal(fields.heightCm);

  const feet = parseDecimal(fields.heightFeet);
  // Pouces facultatifs : « 6 pi » vaut 6 pi 0 po.
  const inches = fields.heightInches.trim() === "" ? 0 : parseDecimal(fields.heightInches);
  if (!Number.isInteger(feet) || !Number.isFinite(inches) || inches < 0 || inches >= INCHES_PER_FOOT) {
    return NaN;
  }
  return feetInchesToCm(feet, inches);
}

// Champs remplis à partir d'une taille en cm.
export function cmToHeightFields(cm: number): HeightFields {
  const { feet, inches } = cmToFeetInches(cm);
  return { heightCm: String(round(cm, 2)), heightFeet: String(feet), heightInches: String(inches) };
}

// Champs convertis d'une unité à l'autre ; inchangés si la taille saisie est invalide.
export function convertHeightFields(fields: HeightFields, from: HeightUnit, to: HeightUnit): HeightFields {
  const cm = heightFieldsToCm(from, fields);
  if (from === to || !Number.isFinite(cm)) {
    // Seulement les champs de taille : l'objet reçu peut porter d'autres valeurs.
    return { heightCm: fields.heightCm, heightFeet: fields.heightFeet, heightInches: fields.heightInches };
  }
  return cmToHeightFields(cm);
}

// « 180 cm » ou « 5 pi 11 po ».
export function formatHeight(cm: number, unit: HeightUnit): string {
  if (unit === HeightUnit.cm) return `${round(cm, 1).toLocaleString("fr-CA")} cm`;
  const { feet, inches } = cmToFeetInches(cm);
  return `${feet} pi ${inches} po`;
}

// ── Rythme ───────────────────────────────────────────────────────────────

// Mêmes rythmes que le backend (WEEKLY_WEIGHT_CHANGE_KG) : 0,5, 1 et 1,5 lb par semaine.
const WEEKLY_CHANGE_LB: Record<GoalPace, number> = {
  slow: 0.5,
  moderate: 1,
  aggressive: 1.5,
};

// « 1 lb / semaine » ou « 0,45 kg / semaine ».
export function paceLabel(pace: GoalPace, unit: WeightUnit): string {
  const pounds = WEEKLY_CHANGE_LB[pace];
  const value = unit === WeightUnit.lbs ? pounds : pounds / LB_PER_KG;
  return `${value.toLocaleString("fr-CA", { maximumFractionDigits: 2 })} ${WEIGHT_UNIT_SYMBOLS[unit]} / semaine`;
}
