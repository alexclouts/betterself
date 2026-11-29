from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr

from betterself.schemas.consumption_schemas import FoodConsumptionRead
from betterself.schemas.food_schemas import FoodRead
from betterself.schemas.goal_schemas import NutritionGoalRead
from betterself.schemas.measurement_schemas import MeasurementRead
from betterself.schemas.profile_schemas import UserProfileRead
from betterself.schemas.target_schemas import GoalTargetRead

"""
Copie des renseignements personnels d'un compte (droits d'accès et de portabilité,
politique de confidentialité). Un seul document JSON, structuré et lisible par
d'autres outils, avec tout ce que l'application conserve sur la personne.

Les empreintes des jetons de sécurité et du mot de passe n'en font pas partie : elles
ne décrivent pas la personne et ne servent qu'à protéger le compte.
"""


# Renseignements du compte et dates techniques.
class AccountExportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    is_active: bool
    created_at: datetime
    email_verified_at: datetime | None
    password_changed_at: datetime | None
    account_notice_sent_at: datetime | None
    terms_accepted_at: datetime | None
    terms_version: str | None


# Ingrédient d'une recette : l'aliment (identifiant et nom) et sa quantité.
class RecipeIngredientExportRead(BaseModel):
    food_id: UUID
    food_name: str
    quantity_g: Decimal


# Recette personnelle, sans les valeurs nutritives calculées (elles viennent des aliments).
class RecipeExportRead(BaseModel):
    id: UUID
    name: str
    description: str | None
    total_weight_g: Decimal
    servings: int
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    ingredients: list[RecipeIngredientExportRead]


class PersonalDataExport(BaseModel):
    # Date de production de la copie.
    exported_at: datetime
    account: AccountExportRead
    profile: UserProfileRead | None
    nutrition_goal: NutritionGoalRead | None
    # Historique des cibles nutritionnelles, de la plus ancienne à la plus récente.
    targets: list[GoalTargetRead]
    measurements: list[MeasurementRead]
    food_consumptions: list[FoodConsumptionRead]
    recipes: list[RecipeExportRead]
    # Aliments ajoutés à la liste commune par la personne.
    created_foods: list[FoodRead]
