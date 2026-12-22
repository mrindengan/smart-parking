"""The app factory. Pattern file: this is how a router is added."""

from fastapi import FastAPI

from app.obs.health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI()
    # The health check has no /v1 prefix (rule A5).
    app.include_router(health_router)
    return app
