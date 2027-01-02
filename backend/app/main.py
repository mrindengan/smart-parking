"""The app factory. Pattern file: this is how a router is added."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.session import make_engine
from app.mqtt.worker import Worker
from app.obs.health import router as health_router
from app.settings import Settings, load_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Tests pass their own settings; the real program loads them."""
    chosen = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # One engine (a pool of connections) and one worker for the life of the app.
        engine = make_engine(chosen.database_url)
        worker = Worker(engine, chosen.mqtt_host, chosen.mqtt_port)
        app.state.engine, app.state.worker = engine, worker
        worker.start()
        yield
        worker.stop()
        engine.dispose()

    app = FastAPI(lifespan=lifespan)
    # The health check has no /v1 prefix (rule A5).
    app.include_router(health_router)
    return app
