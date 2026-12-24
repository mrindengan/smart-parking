"""The app factory. Pattern file: this is how a router is added."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db.session import make_engine
from app.obs.health import router as health_router
from app.settings import Settings, load_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    """Tests pass their own settings; the real program loads them."""
    database_url = (settings or load_settings()).database_url

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # One engine (a pool of connections) for the life of the app.
        app.state.engine = make_engine(database_url)
        yield
        app.state.engine.dispose()

    app = FastAPI(lifespan=lifespan)
    # The health check has no /v1 prefix (rule A5).
    app.include_router(health_router)
    return app
