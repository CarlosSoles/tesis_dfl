from fastapi import APIRouter

from app.api.v1.routes import auth, health, models, plans, predictions, weekly_files

api_router = APIRouter()
api_router.include_router(health.router, tags=["salud"])
api_router.include_router(auth.router, tags=["autenticación"])
api_router.include_router(weekly_files.router, tags=["archivos semanales"])
api_router.include_router(predictions.router, tags=["predicciones"])
api_router.include_router(models.router, tags=["modelos"])
api_router.include_router(plans.router, tags=["planes"])
