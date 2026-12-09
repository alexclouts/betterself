import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ActivityLevel } from "../../api/generated/activityLevel";
import { Sex } from "../../api/generated/sex";
import type { UserProfileRead } from "../../api/generated/userProfileRead";
import Button from "../../components/ui/Button";
import Card from "../../components/ui/Card";
import DetailList from "../../components/ui/DetailList";
import Input from "../../components/ui/Input";
import Select from "../../components/ui/Select";
import { queryKeys } from "../../lib/queryClient";
import { notifySaveResult } from "../../lib/targetUpdate";
import { authService } from "../../services/authService";
import { userService } from "../../services/userService";
import { GoalSection } from "../../components/goal/GoalSection";
import { AccountDataSection } from "../../components/profile/AccountDataSection";
import { InstallAppSection } from "../../components/profile/InstallAppSection";
import { PageHeader } from "../../components/navigation/PageHeader";
import { RequiredMark } from "../../components/ui/RequiredMark";
import { maxBirthYear } from "../../lib/terms";
import { HeightInput } from "../../components/ui/HeightInput";
import { SegmentedControl } from "../../components/ui/SegmentedControl";
import {
  HEIGHT_UNIT_LABELS,
  HEIGHT_UNIT_OPTIONS,
  HeightUnit,
  WEIGHT_UNIT_LABELS,
  WEIGHT_UNIT_OPTIONS,
  WeightUnit,
  cmToHeightFields,
  formatHeight,
  heightFieldsToCm,
  toHeightUnit,
  toWeightUnit,
  type HeightFields,
} from "../../lib/measurementUnits";

const SEX_LABELS: Record<Sex, string> = {
  male: "Homme",
  female: "Femme",
  other: "Autre",
};

const ACTIVITY_LABELS: Record<ActivityLevel, string> = {
  sedentary: "Sédentaire",
  lightly_active: "Légèrement actif",
  moderately_active: "Modérément actif",
  very_active: "Très actif",
  extremely_active: "Extrêmement actif",
};

// Mêmes bornes que le backend (UserProfileUpdate).
const FIRST_NAME_MAX = 100;
const MIN_BIRTH_YEAR = 1900;
const MIN_HEIGHT_CM = 100;
const MAX_HEIGHT_CM = 250;

// Valeurs du formulaire, gardées en texte pendant la saisie. La taille se saisit
// dans l'unité préférée (heightCm, ou heightFeet et heightInches).
type ProfileForm = HeightFields & {
  firstName: string;
  yearOfBirth: string;
  sex: Sex;
  activityLevel: ActivityLevel;
  weightUnit: WeightUnit;
  heightUnit: HeightUnit;
};

function toForm(profile: UserProfileRead): ProfileForm {
  return {
    firstName: profile.first_name ?? "",
    yearOfBirth: String(profile.year_of_birth),
    sex: profile.sex,
    ...cmToHeightFields(Number(profile.height_cm)),
    activityLevel: profile.activity_level,
    weightUnit: toWeightUnit(profile.weight_unit),
    heightUnit: toHeightUnit(profile.height_unit),
  };
}

/*
 * Taille à envoyer, en cm. En pieds et pouces, la conversion arrondit au pouce :
 * si les champs n'ont pas bougé, on renvoie la taille enregistrée telle quelle
 * pour ne pas la modifier (ni recalculer la cible) sans raison.
 */
function heightToSubmit(form: ProfileForm, profile: UserProfileRead): number {
  const saved = Number(profile.height_cm);
  const untouched = cmToHeightFields(saved);
  const unchanged =
    form.heightUnit === HeightUnit.cm
      ? heightFieldsToCm(HeightUnit.cm, form) === saved
      : form.heightFeet === untouched.heightFeet && form.heightInches === untouched.heightInches;
  if (unchanged) return saved;
  return Math.round(heightFieldsToCm(form.heightUnit, form) * 100) / 100;
}

// Messages d'erreur par champ (null si valide). Le format du prénom est vérifié par le backend.
function validate(form: ProfileForm) {
  const maxYear = maxBirthYear();
  const year = Number(form.yearOfBirth);
  const height = heightFieldsToCm(form.heightUnit, form);

  return {
    firstName:
      form.firstName.trim().length > FIRST_NAME_MAX ? `Maximum ${FIRST_NAME_MAX} caractères.` : null,
    yearOfBirth:
      !/^\d{4}$/.test(form.yearOfBirth.trim()) || year < MIN_BIRTH_YEAR || year > maxYear
        ? `Entre ${MIN_BIRTH_YEAR} et ${maxYear}.`
        : null,
    heightCm:
      !Number.isFinite(height) || height < MIN_HEIGHT_CM || height > MAX_HEIGHT_CM
        ? form.heightUnit === HeightUnit.cm
          ? `Entre ${MIN_HEIGHT_CM} et ${MAX_HEIGHT_CM} cm.`
          : "Entre 3 pi 4 po et 8 pi 2 po (pouces de 0 à 11)."
        : null,
  };
}

// Page « Mon profil » : consultation et modification du profil.
export function ProfilePage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  // Même clé que l'accueil : le profil déjà chargé s'affiche immédiatement.
  const profileQuery = useQuery({
    queryKey: queryKeys.profile,
    queryFn: () => userService.getProfile(),
  });
  const userQuery = useQuery({
    queryKey: queryKeys.currentUser,
    queryFn: () => userService.getCurrentUser(),
  });

  // null : mode consultation ; sinon, valeurs du formulaire de modification.
  const [form, setForm] = useState<ProfileForm | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const profile = profileQuery.data;
  const loadError = profileQuery.error?.message ?? userQuery.error?.message ?? null;

  function handleLogout() {
    authService.logout();
    navigate("/login", { replace: true });
  }

  function startEditing() {
    if (!profile) return;
    setForm(toForm(profile));
    setError(null);
  }

  function update<K extends keyof ProfileForm>(key: K, value: ProfileForm[K]) {
    setForm((prev) => (prev ? { ...prev, [key]: value } : prev));
  }

  const fieldErrors = form ? validate(form) : null;
  const canSubmit =
    form !== null && fieldErrors !== null && Object.values(fieldErrors).every((e) => e === null) && !isSubmitting;

  async function handleSubmit(event: React.SubmitEvent) {
    event.preventDefault();
    if (!form || !profile || !canSubmit) return;

    setIsSubmitting(true);
    setError(null);

    try {
      const { target_update, ...updated } = await userService.updateProfile({
        first_name: form.firstName.trim() || null,
        year_of_birth: Number(form.yearOfBirth),
        sex: form.sex,
        height_cm: heightToSubmit(form, profile),
        activity_level: form.activityLevel,
        weight_unit: form.weightUnit,
        height_unit: form.heightUnit,
      });
      // Met à jour le cache : l'accueil affiche aussitôt le nouveau prénom.
      queryClient.setQueryData(queryKeys.profile, updated);
      // Le backend recalcule la cible si la taille, l'âge, le sexe ou l'activité ont changé.
      void queryClient.invalidateQueries({ queryKey: queryKeys.currentTarget });
      notifySaveResult("Votre profil a été mis à jour avec succès.", target_update);
      setForm(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible d’enregistrer votre profil.");
    } finally {
      setIsSubmitting(false);
    }
  }

  const rows = profile
    ? [
        { label: "Prénom", value: profile.first_name?.trim() || "Non défini" },
        { label: "Courriel", value: userQuery.data?.email ?? "…" },
        {
          label: "Année de naissance",
          value: `${profile.year_of_birth} (${new Date().getFullYear() - profile.year_of_birth} ans)`,
        },
        { label: "Sexe", value: SEX_LABELS[profile.sex] },
        { label: "Taille", value: formatHeight(Number(profile.height_cm), toHeightUnit(profile.height_unit)) },
        { label: "Niveau d’activité", value: ACTIVITY_LABELS[profile.activity_level] },
        {
          label: "Unités",
          value: `Poids en ${WEIGHT_UNIT_LABELS[toWeightUnit(profile.weight_unit)]}, taille en ${HEIGHT_UNIT_LABELS[toHeightUnit(profile.height_unit)]}`,
        },
      ]
    : [];

  return (
    <main className="mx-auto w-full max-w-md px-4 py-6">
      <PageHeader onBack={() => navigate(-1)} />

      <h1>Mon profil</h1>

      {profileQuery.isPending ? (
        <p>Chargement de votre profil…</p>
      ) : loadError ? (
        <p className="text-danger" role="alert">{loadError}</p>
      ) : form && fieldErrors ? (
        <form onSubmit={handleSubmit} className="space-y-4 text-left" noValidate>
          <label className="block">
            <span className="text-sm font-medium">Prénom</span>
            <Input
              value={form.firstName}
              onChange={(event) => update("firstName", event.target.value)}
              maxLength={FIRST_NAME_MAX}
              autoComplete="given-name"
              className="mt-1"
              aria-invalid={fieldErrors.firstName !== null}
            />
            {fieldErrors.firstName && (
              <span className="mt-1 block text-sm text-danger">{fieldErrors.firstName}</span>
            )}
          </label>

          <label className="block">
            <span className="text-sm font-medium">Année de naissance <RequiredMark /></span>
            <Input
              type="text"
              inputMode="numeric"
              value={form.yearOfBirth}
              onChange={(event) => update("yearOfBirth", event.target.value)}
              className="mt-1"
              aria-invalid={fieldErrors.yearOfBirth !== null}
              required
            />
            {fieldErrors.yearOfBirth && (
              <span className="mt-1 block text-sm text-danger">{fieldErrors.yearOfBirth}</span>
            )}
          </label>

          <label className="block">
            <span className="text-sm font-medium">Sexe <RequiredMark /></span>
            <Select
              value={form.sex}
              onChange={(event) => update("sex", event.target.value as Sex)}
              className="mt-1"
            >
              {Object.values(Sex).map((value) => (
                <option key={value} value={value}>{SEX_LABELS[value]}</option>
              ))}
            </Select>
          </label>

          <div>
            <label htmlFor="profile-height" className="text-sm font-medium">
              Taille ({form.heightUnit === HeightUnit.cm ? "cm" : "pieds et pouces"}) <RequiredMark />
            </label>
            <HeightInput
              id="profile-height"
              unit={form.heightUnit}
              value={form}
              onChange={(patch) => setForm((prev) => (prev ? { ...prev, ...patch } : prev))}
              invalid={fieldErrors.heightCm !== null}
              className="mt-1"
            />
            {fieldErrors.heightCm && (
              <span className="mt-1 block text-sm text-danger">{fieldErrors.heightCm}</span>
            )}
          </div>

          <label className="block">
            <span className="text-sm font-medium">Niveau d’activité <RequiredMark /></span>
            <Select
              value={form.activityLevel}
              onChange={(event) => update("activityLevel", event.target.value as ActivityLevel)}
              className="mt-1"
            >
              {Object.values(ActivityLevel).map((value) => (
                <option key={value} value={value}>{ACTIVITY_LABELS[value]}</option>
              ))}
            </Select>
          </label>

          <fieldset className="mt-4">
            <legend className="text-sm font-medium">Unités de mesure</legend>
            <Card className="mt-2 w-full space-y-2 bg-surface px-3 py-3">
              <div className="flex items-center justify-between gap-2">
                <span>Poids</span>
                <SegmentedControl
                  label="Unité de poids"
                  options={WEIGHT_UNIT_OPTIONS}
                  value={form.weightUnit}
                  onChange={(value) => update("weightUnit", value)}
                  color="neutral"
                  stretch
                  className="w-36"
                />
              </div>
              <div className="flex items-center justify-between gap-3">
                <span>Taille</span>
                <SegmentedControl
                  label="Unité de taille"
                  options={HEIGHT_UNIT_OPTIONS}
                  value={form.heightUnit}
                  onChange={(value) =>
                    setForm((prev) => {
                      if (!prev || !profile) return prev;
                      // Repart de la taille enregistrée si elle n'a pas été modifiée : pas d'arrondi cumulé.
                      const cm = heightToSubmit(prev, profile);
                      const fields = Number.isFinite(cm) ? cmToHeightFields(cm) : {};
                      return { ...prev, heightUnit: value, ...fields };
                    })
                  }
                  color="neutral"
                  stretch
                  className="w-36"
                />
              </div>
            </Card>
          </fieldset>

          {error && <p className="text-danger" role="alert">{error}</p>}

          <div className="mt-6 grid grid-cols-2 gap-2">
            <Button type="button" variant="secondary" onClick={() => setForm(null)} disabled={isSubmitting}>
              Annuler
            </Button>
            <Button type="submit" className="font-bold" disabled={!canSubmit}>
              {isSubmitting ? "Enregistrement…" : "Enregistrer"}
            </Button>
          </div>
        </form>
      ) : (
        <>
          <Card className="w-full bg-surface">
            <DetailList rows={rows} />
          </Card>

          <Button className="mt-4 w-full font-bold" onClick={startEditing}>
            Modifier
          </Button>

          <GoalSection />

                {/* La déconnexion reste disponible même si le profil ne peut pas être chargé,
          mais pas pendant la modification : on termine ou annule d'abord. */}
          {!form && (
            <Button type="button" onClick={handleLogout} className="mt-4 w-full font-bold">
              Se déconnecter
            </Button>
          )}
          <InstallAppSection />
          <AccountDataSection />
        </>
      )}
    </main>
  );
}
