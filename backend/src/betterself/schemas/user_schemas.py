from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictBool, field_validator

from betterself.core.terms import TERMS_VERSION


# Acceptation des conditions d'utilisation et de la politique de confidentialité :
# la case cochée et la version affichée à la personne. Sert à l'inscription et à
# l'acceptation d'une nouvelle version par un compte existant.
class TermsAcceptance(BaseModel):
    # La case « J'accepte les conditions d'utilisation » : doit être cochée (true).
    terms_accepted: StrictBool
    # Version des conditions affichées à la personne (core/terms.py).
    terms_version: str = Field(max_length=20, examples=[TERMS_VERSION])

    @field_validator("terms_accepted")
    @classmethod
    def validate_terms_accepted(cls, value: bool) -> bool:
        if not value:
            raise ValueError(
                "Vous devez accepter les conditions d'utilisation et la politique de confidentialité."
            )
        return value

    # Une ancienne version (page restée ouverte pendant une mise à jour du texte) est
    # refusée : la personne doit relire et accepter la version en vigueur.
    @field_validator("terms_version")
    @classmethod
    def validate_terms_version(cls, value: str) -> str:
        if value != TERMS_VERSION:
            raise ValueError(
                "Les conditions d'utilisation ont été mises à jour. "
                "Rechargez la page pour lire et accepter la nouvelle version."
            )
        return value


# Valide le les données d'entrée pour la création d'un utilisateur
class UserCreate(TermsAcceptance):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

# Valide les données d'entrée pour la lecture des informations d'un utilisateur
class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    is_active: bool
    # Version des conditions acceptée par la personne, et date de l'acceptation.
    # None pour un compte créé avant l'ajout des conditions.
    terms_version: str | None
    terms_accepted_at: datetime | None
    # Faux si la personne n'a pas encore accepté la version en vigueur des conditions :
    # l'application lui demande alors de les accepter avant de continuer.
    terms_up_to_date: bool


# Jeton d'accès pour l'authentification
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

# Réponse contenant seulement un message pour l'utilisateur
class MessageResponse(BaseModel):
    message: str

# Jeton reçu par courriel pour confirmer l'adresse
class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)
    # Mot de passe du compte : prouve que la personne qui confirme est celle qui s'est inscrite.
    password: str = Field(min_length=1, max_length=128)

# Demande d'un nouveau lien de vérification
class ResendVerificationRequest(BaseModel):
    email: EmailStr

# Demande d'un lien de réinitialisation du mot de passe
class ForgotPasswordRequest(BaseModel):
    email: EmailStr

# Jeton reçu par courriel et nouveau mot de passe
class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)
    # Mêmes règles qu'à l'inscription (UserCreate).
    password: str = Field(min_length=8, max_length=128)


# Suppression du compte : le mot de passe confirme que c'est bien la personne
# titulaire du compte qui la demande (et non quelqu'un devant une session restée ouverte).
class AccountDeletionRequest(BaseModel):
    password: str = Field(min_length=1, max_length=128)
