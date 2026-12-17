from fastapi import APIRouter

from app.api.v1.routes import (
    audit_logs,
    auth,
    health,
    models,
    plans,
    prediction_history,
    predictions,
    users,
    weekly_files,
)

api_router = APIRouter()
api_router.include_router(audit_logs.router, tags=["auditoría"])
api_router.include_router(health.router, tags=["salud"])
api_router.include_router(auth.router, tags=["autenticación"])
api_router.include_router(weekly_files.router, tags=["archivos semanales"])
api_router.include_router(predictions.router, tags=["predicciones"])
api_router.include_router(prediction_history.router, tags=["predicciones"])
api_router.include_router(models.router, tags=["modelos"])
api_router.include_router(plans.router, tags=["planes"])
api_router.include_router(users.router, tags=["usuarios"])
