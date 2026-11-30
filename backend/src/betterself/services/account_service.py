from datetime import datetime, timezone

from betterself.core.exceptions import IncorrectPassword
from betterself.core.security import verify_password
from betterself.models.user_models import User
from betterself.repos.personal_data_repo import PersonalDataRepository
from betterself.repos.user_repo import UserRepository
from betterself.schemas.account_schemas import (
    AccountExportRead,
    PersonalDataExport,
    RecipeExportRead,
    RecipeIngredientExportRead,
)
from betterself.schemas.consumption_schemas import FoodConsumptionRead
from betterself.schemas.food_schemas import FoodRead
from betterself.schemas.goal_schemas import NutritionGoalRead
from betterself.schemas.measurement_schemas import MeasurementRead
from betterself.schemas.profile_schemas import UserProfileRead
from betterself.schemas.target_schemas import GoalTargetRead
from betterself.schemas.user_schemas import TermsAcceptance

"""
Droits de la personne sur son compte, décrits dans la politique de confidentialité :
  - accepter une nouvelle version des conditions;
  - obtenir une copie de ses renseignements (accès et portabilité);
  - supprimer son compte (retrait du consentement).
"""


class AccountService:
    def __init__(
        self,
        user_repository: UserRepository,
        personal_data_repository: PersonalDataRepository,
    ):
        self.user_repository = user_repository
        self.personal_data_repository = personal_data_repository


    # Enregistre l'acceptation de la version en vigueur des conditions. Le schéma a
    # déjà refusé une case non cochée ou une autre version.
    def accept_terms(self, user: User, data: TermsAcceptance) -> User:
        user.terms_accepted_at = datetime.now(timezone.utc)
        user.terms_version = data.terms_version
        return user


    # Rassemble tous les renseignements personnels du compte dans un seul document.
    def export_data(self, user: User) -> PersonalDataExport:
        repo = self.personal_data_repository
        profile = repo.get_profile(user.id)
        goal = repo.get_nutrition_goal(user.id)

        return PersonalDataExport(
            exported_at=datetime.now(timezone.utc),
            account=AccountExportRead.model_validate(user),
            profile=UserProfileRead.model_validate(profile) if profile else None,
            nutrition_goal=NutritionGoalRead.model_validate(goal) if goal else None,
            targets=[GoalTargetRead.model_validate(t) for t in repo.list_targets(user.id)],
            measurements=[MeasurementRead.model_validate(m) for m in repo.list_measurements(user.id)],
            food_consumptions=[
                FoodConsumptionRead.model_validate(c) for c in repo.list_consumptions(user.id)
            ],
            recipes=[
                RecipeExportRead(
                    id=recipe.id,
                    name=recipe.name,
                    description=recipe.description,
                    total_weight_g=recipe.total_weight_g,
                    servings=recipe.servings,
                    is_archived=recipe.is_archived,
                    created_at=recipe.created_at,
                    updated_at=recipe.updated_at,
                    ingredients=[
                        RecipeIngredientExportRead(
                            food_id=ingredient.food_id,
                            food_name=ingredient.food.name,
                            quantity_g=ingredient.quantity_g,
                        )
                        for ingredient in recipe.ingredients
                    ],
                )
                for recipe in repo.list_recipes(user.id)
            ],
            created_foods=[FoodRead.model_validate(f) for f in repo.list_created_foods(user.id)],
        )


    # Supprime le compte et toutes les données qui s'y rattachent, après avoir vérifié
    # le mot de passe. Lève IncorrectPassword si le mot de passe ne correspond pas.
    def delete_account(self, user: User, password: str) -> None:
        if not verify_password(password, user.pwd_hash):
            raise IncorrectPassword()
        self.user_repository.delete(user.id)
