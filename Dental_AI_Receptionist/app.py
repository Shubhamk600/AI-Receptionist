from fastapi import FastAPI

from api.booking_routes import router as booking_router
from api.receptionist_routes import router as receptionist_router
from api.twilio_routes import router as twilio_router
from config import get_settings
from modules.logger import logger


settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="AI Receptionist backend for a dental clinic academic project.",
)

app.include_router(booking_router)
app.include_router(receptionist_router)
app.include_router(twilio_router)


@app.get("/", tags=["Health"])
def root() -> dict[str, str]:
    return {
        "app": settings.app_name,
        "status": "running",
        "environment": settings.app_env,
    }


@app.on_event("startup")
def on_startup() -> None:
    settings.ensure_runtime_directories()
    logger.info(f"{settings.app_name} started")
