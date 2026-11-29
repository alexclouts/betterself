import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from betterself.models.consumption_models import FoodConsumption
from betterself.models.food_models import Food
from betterself.models.goal_models import NutritionGoal
from betterself.models.measurement_models import Measurement
from betterself.models.profile_models import UserProfile
from betterself.models.recipe_models import Recipe, RecipeIngredient
from betterself.models.target_models import GoalTarget

"""
Lecture de tous les renseignements personnels d'un utilisateur, pour la copie
demandée au titre des droits d'accès et de portabilité (AccountService.export_data).
Chaque liste est triée dans l'ordre chronologique.
"""


class PersonalDataRepository:
    def __init__(self, db: Session):
        self.db = db


    def get_profile(self, user_id: uuid.UUID) -> UserProfile | None:
        return self.db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))


    def get_nutrition_goal(self, user_id: uuid.UUID) -> NutritionGoal | None:
        return self.db.scalar(select(NutritionGoal).where(NutritionGoal.user_id == user_id))


    def list_targets(self, user_id: uuid.UUID) -> list[GoalTarget]:
        return list(self.db.scalars(
            select(GoalTarget)
            .where(GoalTarget.user_id == user_id)
            .order_by(GoalTarget.valid_from, GoalTarget.created_at)
        ))


    def list_measurements(self, user_id: uuid.UUID) -> list[Measurement]:
        return list(self.db.scalars(
            select(Measurement)
            .where(Measurement.user_id == user_id)
            .order_by(Measurement.date, Measurement.id)
        ))


    def list_consumptions(self, user_id: uuid.UUID) -> list[FoodConsumption]:
        return list(self.db.scalars(
            select(FoodConsumption)
            .where(FoodConsumption.user_id == user_id)
            .order_by(FoodConsumption.consumed_at, FoodConsumption.created_at)
        ))


    # Recettes, archivées comprises, avec leurs ingrédients et le nom de chaque aliment.
    def list_recipes(self, user_id: uuid.UUID) -> list[Recipe]:
        return list(self.db.scalars(
            select(Recipe)
            .where(Recipe.user_id == user_id)
            .options(selectinload(Recipe.ingredients).selectinload(RecipeIngredient.food))
            .order_by(Recipe.created_at)
        ))


    # Aliments que l'utilisateur a ajoutés à la liste commune.
    def list_created_foods(self, user_id: uuid.UUID) -> list[Food]:
        return list(self.db.scalars(
            select(Food)
            .where(Food.created_by_user_id == user_id)
            .order_by(Food.created_at)
        ))
