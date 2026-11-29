import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from datetime import datetime, timedelta, timezone
from jose import jwt

from betterself.core.config import settings


"""
Fonctions pour le hachage et la vérification des mots de passe en utilisant l'algorithme Argon2.

"""

# Initialisation du hacheur de mots de passe Argon2
pwd_hasher = PasswordHasher()

# Fonction pour hacher un mot de passe
def hash_password(password: str) -> str:
    return pwd_hasher.hash(password)

# Fonction pour vérifier un mot de passe par rapport à son hachage
def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        pwd_hasher.verify(password_hash, plain_password)
        return True
    except VerifyMismatchError:
        return False


"""
Crée un jeton d'accès JWT pour l'utilisateur spécifié.

"""
def create_access_token(subject:str) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)
    # Le jeton contient la date d'expiration, la date d'émission (iat) et
    # l'identifiant de l'utilisateur (subject). La date d'émission sert à refuser
    # les jetons émis avant un changement de mot de passe.
    to_encode = {"exp": expire, "iat": now, "sub": str(subject)}

    # Encode le jeton en utilisant la clé secrète et l'algorithme spécifiés dans les paramètres de configuration.
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt

# Vrai si le jeton d'accès a été émis avant le dernier changement de mot de passe.
# Changer de mot de passe déconnecte ainsi toutes les sessions ouvertes.
# iat est en secondes entières : password_changed_at est donc arrondi à la seconde
# (voir mark_password_changed), sinon le jeton émis juste après le changement serait refusé.
# Un jeton sans iat (émis avant l'ajout de ce champ) est refusé dès qu'un changement a eu lieu.
def issued_before_password_change(payload: dict, password_changed_at: datetime | None) -> bool:
    if password_changed_at is None:
        return False
    issued_at = payload.get("iat")
    if not isinstance(issued_at, (int, float)):
        return True
    return issued_at < password_changed_at.timestamp()


# Date à enregistrer dans User.password_changed_at, arrondie à la seconde (voir plus haut).
def password_changed_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


"""
Jetons aléatoires opaques : liens envoyés par courriel (vérification de l'adresse,
réinitialisation du mot de passe) et jetons de rafraîchissement de session.

Le jeton est aléatoire et long : un simple SHA-256 suffit pour le stocker.
Argon2 est lent exprès pour protéger des mots de passe faibles, ce qui
n'est pas utile ici.
"""

# Génère un jeton aléatoire. Retourne le jeton en clair (à envoyer) et son hash (à stocker).
def generate_email_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    return token, hash_email_token(token)


# Calcule le hash d'un jeton reçu, pour le chercher dans la base de données.
def hash_email_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
