"""Health check (rule A).

Pattern file for every route: a typed response model, a thin route, the rule in a plain function.
"""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError

router = APIRouter()


class Health(BaseModel):
    # "down" is never sent: an API that is down cannot answer.
    status: Literal["ok", "degraded"]
    db: bool
    broker: bool
    last_event_age_s: int | None


def health_status(*, db: bool, broker: bool) -> Literal["ok", "degraded"]:
    """The rule: ok only when the database and the broker are both connected."""
    return "ok" if db and broker else "degraded"


def db_reachable(engine: Engine) -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except OperationalError:
        return False
    return True


@router.get("/healthz")
def healthz(request: Request) -> Health:
    db = db_reachable(request.app.state.engine)
    # Slice 4 makes `broker` real.
    broker = False
    return Health(
        status=health_status(db=db, broker=broker),
        db=db,
        broker=broker,
        last_event_age_s=None,
    )
