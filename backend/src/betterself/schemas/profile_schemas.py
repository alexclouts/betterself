from enum import Enum
import re
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from betterself.core.terms import validate_birth_year
from betterself.schemas.target_update_schemas import TargetUpdateRead

# Enum représentant le sexe d'un utilisateur.
class Sex(str, Enum):
    male = "male"
    female = "female"
    other = "other"

class ActivityLevel(str, Enum):
    SEDENTARY = "sedentary"
    LIGHTLY_ACTIVE = "lightly_active"
    MODERATELY_ACTIVE = "moderately_active"
    VERY_ACTIVE = "very_active"
    EXTREMELY_ACTIVE = "extremely_active"


# Unité d'affichage et de saisie du poids. Les poids restent stockés en kg.
class WeightUnit(str, Enum):
    KG = "kg"
    LB = "lbs"


# Unité d'affichage et de saisie de la taille. La taille reste stockée en cm.
class HeightUnit(str, Enum):
    CM = "cm"
    FT_IN = "ft_in"


"""
Représentation d'un profil utilisateur renvoyée par l'API.
"""
class UserProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    first_name: str | None
    year_of_birth: int
    sex: Sex
    height_cm: Decimal
    activity_level: ActivityLevel
    weight_unit: WeightUnit
    height_unit: HeightUnit
    updated_at: datetime


"""
Réponse à la modification du profil : le profil, plus le résultat du recalcul
automatique de la cible nutritionnelle (null si aucun recalcul n'a été tenté).
"""
class UserProfileUpdatedRead(UserProfileRead):
    target_update: TargetUpdateRead | None = None


class UserProfileUpdate(BaseModel):
    first_name: str | None = Field(
        default=None,
        max_length=100,
        examples=["Alex"],
    )

    year_of_birth: int = Field(
        ge=1900,
        le=date.today().year,
        examples=[1996],
    )

    sex: Sex = Field(
        examples=["male"],
    )
    # Validation de grandeur : la taille doit être comprise entre 100 et 250 cm.
    height_cm: Decimal = Field(
        ge=100,
        le=250,
        examples=[175],
    )

    activity_level: ActivityLevel = Field(
        examples=["moderately_active"],
    )

    # Préférences d'unités : None conserve la valeur actuelle (kg et cm à la création).
    weight_unit: WeightUnit | None = Field(
        default=None,
        examples=["lbs"],
    )

    height_unit: HeightUnit | None = Field(
        default=None,
        examples=["cm"],
    )

    # Validateur pour l'année de naissance : utilise la fonction utilitaire validate_birth_year.
    @field_validator("year_of_birth")
    @classmethod
    def validate_year_of_birth(cls, value: int) -> int:
        return validate_birth_year(value)

    # Validateur pour le prénom : supprime les espaces superflus et vérifie les caractères autorisés.
    @field_validator("first_name")
    @classmethod
    def validate_first_name(cls, value: str | None) -> str | None:
        if value is None:
            return value

        value = value.strip()

        if not value:
            return None

        # Lettres Unicode, espaces, apostrophes typographiques/droites,
        # tirets simples et points.
        allowed_pattern = re.compile(
            r"^[^\W\d_]+(?:[ '\-\.][^\W\d_]+)*$",
            re.UNICODE,
        )

        if not allowed_pattern.fullmatch(value):
            raise ValueError(
                "Le prénom contient des caractères non autorisés."
            )
        return value