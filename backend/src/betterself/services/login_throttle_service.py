import hashlib
import math
from datetime import datetime, timedelta, timezone

from betterself.core.config import settings
from betterself.core.exceptions import TooManyLoginAttempts
from betterself.repos.login_attempt_repo import LoginAttemptRepository

"""
Limite les essais de mots de passe en série sur une même adresse courriel.

Les LOGIN_MAX_ATTEMPTS premières tentatives sont libres. Ensuite, chaque tentative
additionnelle impose une attente avant la suivante : LOGIN_RETRY_DELAY_SECONDS, puis
le double à chaque nouvel essai, jusqu'à LOGIN_RETRY_DELAY_MAX_SECONDS. Avec les valeurs
par défaut : 5 essais libres, puis 30 s, 1 min, 2 min, 4 min, 8 min, 15 min, 15 min...

Le compteur repart à zéro après une connexion réussie, ou après
LOGIN_ATTEMPTS_RESET_MINUTES sans tentative.

Toutes les tentatives comptent, bonnes ou mauvaises : la tentative est enregistrée
avant la vérification du mot de passe (voir login_user dans auth_router.py). Ainsi, des
requêtes simultanées ne peuvent pas passer entre la vérification et l'enregistrement.
"""


def hash_login_email(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


# Attente imposée après la tentative numéro `attempt_count` (0 si elle est libre).
def retry_delay(attempt_count: int) -> timedelta:
    extra = attempt_count - settings.login_max_attempts
    if extra < 0:
        return timedelta(0)
    # Plafonne l'exposant avant le calcul : 2 ** extra grandit sans limite.
    seconds = settings.login_retry_delay_seconds * 2 ** min(extra, 32)
    return timedelta(seconds=min(seconds, settings.login_retry_delay_max_seconds))


class LoginThrottleService:
    def __init__(self, repository: LoginAttemptRepository):
        self.repository = repository


    # Enregistre une tentative pour cette adresse, ou lève TooManyLoginAttempts si
    # l'attente imposée n'est pas terminée (la tentative refusée ne compte pas).
    # `now` sert aux tests.
    def register_attempt(self, email: str, now: datetime | None = None) -> None:
        now = now or datetime.now(timezone.utc)
        attempt = self.repository.get_or_create_for_update(hash_login_email(email))

        reset_after = timedelta(minutes=settings.login_attempts_reset_minutes)
        if attempt.last_attempt_at is not None and now - attempt.last_attempt_at >= reset_after:
            attempt.attempt_count = 0
            attempt.blocked_until = None

        if attempt.blocked_until is not None and now < attempt.blocked_until:
            remaining = (attempt.blocked_until - now).total_seconds()
            raise TooManyLoginAttempts(retry_after_seconds=math.ceil(remaining))

        attempt.attempt_count += 1
        attempt.last_attempt_at = now
        delay = retry_delay(attempt.attempt_count)
        attempt.blocked_until = now + delay if delay else None


    # Connexion réussie : le compteur de l'adresse repart à zéro.
    def reset(self, email: str) -> None:
        self.repository.delete(hash_login_email(email))
