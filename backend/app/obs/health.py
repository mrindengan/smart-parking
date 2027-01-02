"""Health check (rule A).

Pattern file for every route: a typed response model, a thin route, the rule in a plain function.
"""

from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError

from app.mqtt.worker import Worker

router = APIRouter()


class Health(BaseModel):
    # "down" is never sent: an API that is down cannot answer.
    status: Literal["ok", "degraded"]
    db: bool
    broker: bool
    # Seconds since the last message of any sensor; empty when none came since the start.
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
    worker: Worker = request.app.state.worker
    db = db_reachable(request.app.state.engine)
    broker = worker.running and worker.connected
    heard = worker.last_message_at
    return Health(
        status=health_status(db=db, broker=broker),
        db=db,
        broker=broker,
        last_event_age_s=int((datetime.now(UTC) - heard).total_seconds())
        if heard
        else None,
    )
