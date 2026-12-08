import { useQuery } from "@tanstack/react-query";
import { toHeightUnit, toWeightUnit } from "../lib/measurementUnits";
import { queryKeys } from "../lib/queryClient";
import { userService } from "../services/userService";

/*
 * Unités préférées de l'utilisateur, lues dans son profil (même requête que
 * l'accueil et la page Profil : souvent déjà en cache). kg et cm tant que le
 * profil n'est pas chargé ; isLoading permet d'attendre la vraie préférence
 * avant d'initialiser un formulaire.
 */
export function useUnitPreferences() {
  const query = useQuery({
    queryKey: queryKeys.profile,
    queryFn: () => userService.getProfile(),
  });

  return {
    weightUnit: toWeightUnit(query.data?.weight_unit),
    heightUnit: toHeightUnit(query.data?.height_unit),
    isLoading: query.isPending,
  };
}
