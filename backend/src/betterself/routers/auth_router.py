from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, Response, status, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from sqlalchemy.orm import Session
from uuid import UUID

from betterself.repos.user_repo import UserRepository
from betterself.models.user_models import User
from betterself.core.database import get_db
from betterself.core.config import settings
from betterself.schemas.user_schemas import (
    ForgotPasswordRequest,
    MessageResponse,
    ResendVerificationRequest,
    ResetPasswordRequest,
    UserCreate,
    VerifyEmailRequest,
)
from betterself.services.user_service import UserService
from betterself.core.security import (
    create_access_token,
    issued_before_password_change,
    verify_password,
)
from betterself.schemas.user_schemas import Token
from betterself.prefix import AUTH_URL
from betterself.core.exceptions import (
    IncorrectPassword,
    InvalidPasswordResetToken,
    InvalidRefreshToken,
    InvalidVerificationToken,
    TooManyLoginAttempts,
)
from betterself.core.email import Email, EmailSender, get_email_sender, send_email
from betterself.repos.email_verification_repo import EmailVerificationRepository
from betterself.repos.password_reset_repo import PasswordResetRepository
from betterself.repos.refresh_token_repo import RefreshTokenRepository
from betterself.repos.login_attempt_repo import LoginAttemptRepository
from betterself.services.email_verification_service import EmailVerificationService
from betterself.services.password_reset_service import PasswordResetService
from betterself.services.refresh_token_service import RefreshTokenService
from betterself.services.login_throttle_service import LoginThrottleService

from jose import JWTError, jwt


oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{AUTH_URL}/login")

router = APIRouter(
    prefix=AUTH_URL, 
    tags=["Authentication"]
)

def get_user_service(
    session: Session = Depends(get_db),
) -> UserService:
    return UserService(
        user_repository=UserRepository(session),
    )


def get_email_verification_service(
    session: Session = Depends(get_db),
) -> EmailVerificationService:
    return EmailVerificationService(
        token_repository=EmailVerificationRepository(session),
        user_repository=UserRepository(session),
    )


def get_password_reset_service(
    session: Session = Depends(get_db),
) -> PasswordResetService:
    return PasswordResetService(
        token_repository=PasswordResetRepository(session),
        user_repository=UserRepository(session),
    )


def get_refresh_token_service(
    session: Session = Depends(get_db),
) -> RefreshTokenService:
    return RefreshTokenService(
        token_repository=RefreshTokenRepository(session),
        user_repository=UserRepository(session),
    )


def get_login_throttle_service(
    session: Session = Depends(get_db),
) -> LoginThrottleService:
    return LoginThrottleService(repository=LoginAttemptRepository(session))


# Durée d'attente lisible : « 30 secondes », « 2 minutes ».
def format_wait(seconds: int) -> str:
    if seconds < 60:
        return f"{seconds} seconde{'s' if seconds > 1 else ''}"
    minutes = -(-seconds // 60)
    return f"{minutes} minute{'s' if minutes > 1 else ''}"


# Attributs du cookie du jeton de rafraîchissement. HttpOnly : le JavaScript de la page
# ne peut pas le lire (une faille XSS ne peut pas le voler). La suppression doit
# reprendre les mêmes attributs, sinon le navigateur garde le cookie.
def refresh_cookie_options() -> dict:
    return {
        "key": settings.refresh_cookie_name,
        "path": "/",
        "httponly": True,
        "secure": settings.refresh_cookie_secure,
        "samesite": settings.refresh_cookie_samesite,
    }


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        value=token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        **refresh_cookie_options(),
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(**refresh_cookie_options())


# Ouvre une session : jeton d'accès dans la réponse, jeton de rafraîchissement en cookie.
def open_session(response: Response, user: User, refresh_service: RefreshTokenService) -> Token:
    set_refresh_cookie(response, refresh_service.issue(user))
    return Token(access_token=create_access_token(subject=str(user.id)))


# Message identique pour toutes les demandes qui envoient (peut-être) un courriel :
# la réponse ne révèle jamais si une adresse a déjà un compte.
CHECK_INBOX_MESSAGE = (
    "Si l'adresse est valide, un courriel vient de vous être envoyé. "
    "Consultez votre boîte de réception pour continuer."
)


# Message d'un compte suspendu : ne donne pas le motif, qui est communiqué
# directement à la personne quand les circonstances le permettent.
SUSPENDED_ACCOUNT_MESSAGE = (
    "Ce compte est suspendu. Pour en savoir plus, écrivez au responsable de la "
    "protection des renseignements personnels (voir la politique de confidentialité)."
)


# Enregistre les changements, puis programme l'envoi du courriel.
# L'ordre compte : FastAPI exécute les tâches d'arrière-plan avant la fin de get_db,
# donc avant son commit. Sans ce commit explicite, le courriel pourrait partir pour un
# jeton jamais enregistré, et la transaction resterait ouverte pendant l'envoi SMTP.
def commit_then_send(
    session: Session,
    background_tasks: BackgroundTasks,
    email_sender: EmailSender,
    email: Email | None,
) -> None:
    session.commit()
    if email is not None:
        background_tasks.add_task(send_email, email_sender, email)


# Endpoint pour l'enregistrement d'un nouvel utilisateur.
# Le compte est créé non vérifié et un lien de confirmation est envoyé par courriel.
# Si l'adresse a déjà un compte, voir EmailVerificationService.email_after_signup.
# Dans tous les cas, la réponse est la même.
# Une erreur de base de données passe par le gestionnaire de main.py, qui masque son détail.
@router.post("/register", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def register_user(
    user_create: UserCreate,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_db),
    service: UserService = Depends(get_user_service),
    verification_service: EmailVerificationService = Depends(get_email_verification_service),
    email_sender: EmailSender = Depends(get_email_sender),
):
    user, created = service.register(user_create)
    email = verification_service.email_after_signup(user, created)

    commit_then_send(session, background_tasks, email_sender, email)
    return MessageResponse(message=CHECK_INBOX_MESSAGE)


# Endpoint pour confirmer l'adresse courriel avec le jeton reçu par courriel et le
# mot de passe du compte. L'utilisateur est connecté directement : il retourne un jeton d'accès.
@router.post("/verify-email", response_model=Token)
def verify_email(
    payload: VerifyEmailRequest,
    response: Response,
    verification_service: EmailVerificationService = Depends(get_email_verification_service),
    refresh_service: RefreshTokenService = Depends(get_refresh_token_service),
):
    try:
        user = verification_service.verify(payload.token, payload.password)
    except InvalidVerificationToken as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
    except IncorrectPassword as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(error),
        )
    return open_session(response, user, refresh_service)


# Endpoint pour recevoir un nouveau lien de vérification.
# La réponse est toujours la même, que l'adresse existe, soit déjà vérifiée ou non.
@router.post("/resend-verification", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def resend_verification(
    payload: ResendVerificationRequest,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_db),
    verification_service: EmailVerificationService = Depends(get_email_verification_service),
    email_sender: EmailSender = Depends(get_email_sender),
):
    email = verification_service.resend(payload.email)

    commit_then_send(session, background_tasks, email_sender, email)
    return MessageResponse(message=CHECK_INBOX_MESSAGE)


# Endpoint pour recevoir un lien de réinitialisation du mot de passe.
# La réponse est toujours la même, que l'adresse ait un compte ou non.
@router.post("/forgot-password", response_model=MessageResponse, status_code=status.HTTP_202_ACCEPTED)
def forgot_password(
    payload: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_db),
    reset_service: PasswordResetService = Depends(get_password_reset_service),
    email_sender: EmailSender = Depends(get_email_sender),
):
    email = reset_service.request_reset(payload.email)

    commit_then_send(session, background_tasks, email_sender, email)
    return MessageResponse(message=CHECK_INBOX_MESSAGE)


# Endpoint pour choisir un nouveau mot de passe avec le jeton reçu par courriel.
# L'utilisateur est connecté directement : il retourne un jeton d'accès.
@router.post("/reset-password", response_model=Token)
def reset_password(
    payload: ResetPasswordRequest,
    response: Response,
    reset_service: PasswordResetService = Depends(get_password_reset_service),
    refresh_service: RefreshTokenService = Depends(get_refresh_token_service),
):
    try:
        user = reset_service.reset_password(payload.token, payload.password)
    except InvalidPasswordResetToken as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
    # Toutes les sessions ouvertes avec l'ancien mot de passe sont fermées, sur tous
    # les appareils; seule la nouvelle, ouverte ici, continue.
    refresh_service.revoke_all(user.id)
    return open_session(response, user, refresh_service)


# Endpoint pour la connexion d'un utilisateur
@router.post("/login", response_model=Token)
def login_user(
    response: Response,
    form_data: OAuth2PasswordRequestForm=Depends(), 
    session: Session = Depends(get_db),
    service: UserService = Depends(get_user_service),
    refresh_service: RefreshTokenService = Depends(get_refresh_token_service),
    throttle: LoginThrottleService = Depends(get_login_throttle_service),
):
    # Limite des essais : la tentative est comptée avant la vérification du mot de passe,
    # puis enregistrée tout de suite. Le commit est nécessaire, car une erreur (401) annule
    # la transaction de get_db; il libère aussi le verrou de la ligne avant le calcul bcrypt.
    try:
        throttle.register_attempt(form_data.username)
    except TooManyLoginAttempts as error:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Trop de tentatives de connexion. "
                f"Réessayez dans {format_wait(error.retry_after_seconds)}."
            ),
            headers={"Retry-After": str(error.retry_after_seconds)},
        )
    session.commit()

    # Récupère l'utilisateur par son email et vérifie le mot de passe
    user = service.get_user_by_email(form_data.username)

    # Vérifie si l'utilisateur existe et si le mot de passe est correct
    if not user or not verify_password(form_data.password, user.pwd_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Les informations entrées sont invalides.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Le mot de passe est correct : le compteur de tentatives repart à zéro, même si la
    # connexion est refusée plus bas (adresse non confirmée, compte suspendu).
    throttle.reset(form_data.username)
    session.commit()

    # Le mot de passe est correct, mais l'adresse n'est pas confirmée. Ce contrôle vient
    # après celui du mot de passe : il ne révèle rien à quelqu'un qui ne le connaît pas.
    if user.email_verified_at is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Veuillez confirmer votre adresse courriel avant de vous connecter.",
        )

    # Compte suspendu ou fermé par l'exploitant (conditions d'utilisation, « Fin de
    # l'utilisation »). Comme ci-dessus, le contrôle vient après celui du mot de passe.
    # 423 et non 403 : le frontend associe 403 à une adresse non confirmée.
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=SUSPENDED_ACCOUNT_MESSAGE,
        )

    # Jeton d'accès dans la réponse, jeton de rafraîchissement en cookie.
    return open_session(response, user, refresh_service)


# Endpoint pour obtenir un nouveau jeton d'accès avec le cookie de rafraîchissement,
# sans redemander le mot de passe. Le cookie est remplacé par un nouveau à chaque appel.
# 401 si la session ne peut pas continuer : le cookie est alors effacé.
@router.post(
    "/refresh",
    response_model=Token,
    responses={401: {"description": "Session expirée ou révoquée : se reconnecter."}},
)
def refresh_session(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=settings.refresh_cookie_name),
    refresh_service: RefreshTokenService = Depends(get_refresh_token_service),
):
    try:
        result = refresh_service.rotate(refresh_token)
    except InvalidRefreshToken as error:
        # Une réponse retournée (et non une exception) laisse get_db enregistrer
        # la révocation d'une session dont le jeton a été copié.
        error_response = JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": str(error)},
        )
        clear_refresh_cookie(error_response)
        return error_response

    if result.refresh_token is not None:
        set_refresh_cookie(response, result.refresh_token)
    return Token(access_token=create_access_token(subject=str(result.user.id)))


# Endpoint pour se déconnecter : ferme la session du cookie de rafraîchissement et
# l'efface. Toujours 204, même sans cookie valide.
@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    refresh_token: str | None = Cookie(default=None, alias=settings.refresh_cookie_name),
    refresh_service: RefreshTokenService = Depends(get_refresh_token_service),
):
    refresh_service.revoke(refresh_token)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_refresh_cookie(response)
    return response


# Fonction utilitaire pour récupérer l'utilisateur actuellement connecté à partir du jeton d'accès
def read_current_user(
        token: str = Depends(oauth2_scheme), 
        service: UserService = Depends(get_user_service),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Impossible de valider les informations d'identification.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        user_id: str = payload.get("sub")

        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = service.get_user_by_id(UUID(user_id))
    # Compte supprimé ou suspendu (is_active faux) : la session ne continue pas.
    if user is None or not user.is_active:
        raise credentials_exception

    # Jeton émis avant une réinitialisation du mot de passe : la session est fermée.
    if issued_before_password_change(payload, user.password_changed_at):
        raise credentials_exception
    return user