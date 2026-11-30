class RecordNotFound(Exception):
    def __init__(self, message="Entrée introuvable dans la base de données"):
        self.message = message
        super().__init__(self.message)

class DuplicateRecord(Exception):
    def __init__(self, message="Entrée déjà existante dans la base de données"):
        self.message = message
        super().__init__(self.message)

# L'opération laisserait une recette sans ingrédient.
class RecipeWithoutIngredients(Exception):
    def __init__(self, message="Une recette doit contenir au moins un ingrédient."):
        self.message = message
        super().__init__(self.message)

# Le catalogue Open Food Facts n'a pas été construit dans la base de données.
class CatalogUnavailable(Exception):
    def __init__(self, message="Le catalogue Open Food Facts est indisponible"):
        self.message = message
        super().__init__(self.message)

# Le mot de passe entré ne correspond pas à celui du compte.
class IncorrectPassword(Exception):
    def __init__(self, message="Le mot de passe est incorrect."):
        self.message = message
        super().__init__(self.message)

# Le lien de vérification du courriel est inconnu, expiré ou déjà utilisé.
class InvalidVerificationToken(Exception):
    def __init__(self, message="Ce lien de vérification est invalide ou expiré."):
        self.message = message
        super().__init__(self.message)

# Le lien de réinitialisation du mot de passe est inconnu, expiré ou déjà utilisé.
class InvalidPasswordResetToken(Exception):
    def __init__(self, message="Ce lien de réinitialisation est invalide ou expiré."):
        self.message = message
        super().__init__(self.message)

# Le jeton de rafraîchissement est absent, inconnu, expiré, révoqué ou réutilisé :
# la personne doit se reconnecter.
class InvalidRefreshToken(Exception):
    def __init__(self, message="Votre session a expiré. Veuillez vous reconnecter."):
        self.message = message
        super().__init__(self.message)

# Trop de tentatives de connexion pour une adresse : attendre avant de réessayer.
class TooManyLoginAttempts(Exception):
    def __init__(self, retry_after_seconds: int):
        self.retry_after_seconds = retry_after_seconds
        self.message = "Trop de tentatives de connexion."
        super().__init__(self.message)
