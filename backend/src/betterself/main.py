import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from betterself.core.config import settings
from betterself.routers.auth_router import router as auth_router
from betterself.routers.users_router import router as users_router
from betterself.routers.measurement_router import router as measurements_router
from betterself.routers.goal_router import router as goal_router
from betterself.routers.food_router import router as foods_router
from betterself.routers.recipe_router import router as recipes_router
from betterself.routers.consumption_router import router as consumptions_router
from betterself.routers.onboarding_router import router as onboarding_router

logger = logging.getLogger(__name__)

app = FastAPI(
    tittle="BetterSelf API",
    version="0.1.0",
    description="API for BetterSelf project"#
)

# Lu par Settings comme les autres paramètres (variable ALLOWED_ORIGINS ou .env).
# Les espaces autour des virgules et les entrées vides sont ignorés.
allowed_origins = [
    origin.strip()
    for origin in settings.allowed_origins.split(",")
    if origin.strip()
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(measurements_router)
app.include_router(goal_router)
app.include_router(onboarding_router)

app.include_router(foods_router)
app.include_router(recipes_router)
app.include_router(consumptions_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}

# Erreur de base de données : le détail (requête SQL, paramètres) reste dans les
# journaux du serveur, le client reçoit un message générique. Ce gestionnaire
# passe par CORSMiddleware, donc le navigateur lit bien la réponse 500.
@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(
    request: Request,
    exc: SQLAlchemyError,
) -> JSONResponse:
    logger.exception(
        "Database error while handling %s %s",
        request.method,
        request.url.path,
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Une erreur interne est survenue. Réessayez plus tard."
        },
    )
