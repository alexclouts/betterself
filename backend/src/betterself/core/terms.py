"""
Version des conditions d'utilisation et de la politique de confidentialité.

Une inscription doit envoyer cette version exacte : elle prouve que la personne a
accepté le texte en vigueur, et non une ancienne version gardée dans un onglet ouvert.
La même valeur est définie dans le frontend (frontend/src/lib/terms.ts) : changer
les deux en même temps, à chaque modification du texte.
"""
from datetime import date

TERMS_VERSION = "1.0"

# Âge minimal pour utiliser BetterSelf, selon les conditions d'utilisation : au Québec,
# une personne de moins de 14 ans ne peut consentir seule à la collecte de ses
# renseignements personnels (Loi 25). Même valeur dans frontend/src/lib/terms.ts.
# Seule l'année de naissance est connue : on exige l'année courante moins MIN_AGE
# ou avant.
MIN_AGE = 14


def validate_birth_year(value: int) -> int:
    """Refuse une année future ou trop récente pour l'âge minimal (profil et onboarding)."""
    current_year = date.today().year
    if value > current_year:
        raise ValueError("L'année de naissance ne peut pas être dans le futur.")
    if value > current_year - MIN_AGE:
        raise ValueError(f"Vous devez avoir au moins {MIN_AGE} ans pour utiliser BetterSelf.")
    return value
