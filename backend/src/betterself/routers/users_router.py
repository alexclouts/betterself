from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from betterself.schemas.account_schemas import PersonalDataExport
from betterself.schemas.user_schemas import AccountDeletionRequest, TermsAcceptance, UserRead
from betterself.core.exceptions import IncorrectPassword
from betterself.repos.personal_data_repo import PersonalDataRepository
from betterself.repos.user_repo import UserRepository
from betterself.routers.auth_router import clear_refresh_cookie
from betterself.services.account_service import AccountService
from betterself.services.onboarding_service import OnboardingService
from betterself.core.database import get_db
from betterself.core.exceptions import RecordNotFound
from betterself.core.dependencies import get_current_user, get_target_service
from betterself.models.user_models import User
from betterself.schemas.profile_schemas import UserProfileRead, UserProfileUpdate, UserProfileUpdatedRead
from betterself.repos.profile_repo import UserProfileRepository
from betterself.prefix import USERS_URL, PROFILE_URL
from betterself.models.profile_models import UserProfile
from betterself.services.target_service import TargetService
from decimal import Decimal

router = APIRouter(
    prefix=USERS_URL,
    tags=["Users"],
)

def get_onboarding_service(
    session: Session = Depends(get_db),
) -> OnboardingService:
    return OnboardingService(session)

    
def get_account_service(
    session: Session = Depends(get_db),
) -> AccountService:
    return AccountService(
        user_repository=UserRepository(session),
        personal_data_repository=PersonalDataRepository(session),
    )


# Endpoint pour récupérer les informations de l'utilisateur actuellement connecté
@router.get("/me", response_model=UserRead)
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user


# Endpoint pour accepter la version en vigueur des conditions d'utilisation, quand
# elles ont changé depuis l'inscription (terms_up_to_date est faux).
@router.post("/me/terms", response_model=UserRead)
def accept_current_terms(
    data: TermsAcceptance,
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
) -> User:
    return service.accept_terms(current_user, data)


# Endpoint pour obtenir une copie de tous ses renseignements personnels, en JSON
# (droits d'accès et de portabilité de la politique de confidentialité).
@router.get("/me/export", response_model=PersonalDataExport)
def export_personal_data(
    response: Response,
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
) -> PersonalDataExport:
    response.headers["Content-Disposition"] = 'attachment; filename="betterself-mes-donnees.json"'
    # Renseignements sensibles : aucun cache (navigateur ou intermédiaire) ne doit les garder.
    response.headers["Cache-Control"] = "no-store"
    return service.export_data(current_user)


# Endpoint pour supprimer son compte et toutes ses données (retrait du consentement).
# Le mot de passe est exigé. Les sessions disparaissent avec le compte, et le cookie
# de rafraîchissement de cet appareil est effacé.
@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={403: {"description": "Mot de passe incorrect."}},
)
def delete_current_user(
    data: AccountDeletionRequest,
    current_user: User = Depends(get_current_user),
    service: AccountService = Depends(get_account_service),
):
    try:
        service.delete_account(current_user, data.password)
    except IncorrectPassword as error:
        # 403 et non 401 : le frontend traite un 401 comme une session expirée.
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(error),
        )
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_refresh_cookie(response)
    return response


def get_user_profile_repository(
    db: Session = Depends(get_db),
) -> UserProfileRepository:
    return UserProfileRepository(db)


# Fonction pour récupérer le profil de l'utilisateur connecté
@router.get(
    PROFILE_URL,
    response_model=UserProfileRead,
)
def get_current_user_profile(
    current_user: User = Depends(get_current_user),
    service: UserProfileRepository = Depends(get_user_profile_repository),
):
    try:
        return service.get_profile_or_404(current_user)
    except RecordNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aucun profil utilisateur n'a été trouvé.",
        )


# Champs du profil utilisés par le calcul de la cible nutritionnelle.
# Decimal(str(...)) : 180 et 180.00 doivent être considérés égaux.
def _target_inputs(profile: UserProfile) -> tuple:
    return (
        profile.sex,
        profile.year_of_birth,
        Decimal(str(profile.height_cm)),
        profile.activity_level,
    )


# Fonction pour créer ou mettre à jour le profil de l'utilisateur connecté
@router.put(PROFILE_URL, response_model=UserProfileUpdatedRead)
def create_or_update_current_user_profile(
    data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    service: UserProfileRepository = Depends(get_user_profile_repository),
    target_service: TargetService = Depends(get_target_service),
):
    # Le repository ne retourne que le profil : on détermine avant l'appel
    # s'il s'agit d'une création (201) ou d'une mise à jour (200).
    existing = service.get_by_user(current_user)
    created = existing is None
    previous = _target_inputs(existing) if existing is not None else None

    profile = service.create_or_update_profile(
        user=current_user,
        data=data
    )

    # Recalcule la cible seulement si un champ utilisé par le calcul a changé
    # (le prénom, par exemple, n'a aucun effet).
    target_update = None
    if previous is not None and previous != _target_inputs(profile):
        target_update = target_service.refresh_active_target(current_user)

    response = UserProfileUpdatedRead.model_validate(profile).model_copy(
        update={"target_update": target_update}
    )
    if created:
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content=response.model_dump(mode="json"),
        )
    return response