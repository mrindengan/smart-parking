"""Health check (rule A).

Pattern file for every route: a typed response model, a thin route, the rule in a plain function.
"""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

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


@router.get("/healthz")
def healthz() -> Health:
    # Nothing is connected yet. Slice 2 makes `db` real, slice 4 makes `broker` real.
    db = False
    broker = False
    return Health(
        status=health_status(db=db, broker=broker),
        db=db,
        broker=broker,
        last_event_age_s=None,
    )
