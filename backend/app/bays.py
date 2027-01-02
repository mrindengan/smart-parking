"""The look at a bay: read what we know, work out the sign, save it.

Pattern file for every change of a bay: lock, load, decide, save, and only then tell others. The
functions here save; the caller sends the signs they return.
"""

import logging
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import cast

from sqlalchemy import Engine, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db import models as m
from app.db.facts import load_facts
from app.db.session import unit_of_work
from app.domain.state_machine import Changed, Decision, Source, State, decide, effects

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Sign:
    """What the sign above a bay must show."""

    lot_id: uuid.UUID
    bay_id: uuid.UUID
    state: State
    since: datetime
    sv: int


class Lookout:
    """Looks at bays, one by one: a bay that cannot be worked out does not stop the others."""

    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        self._failed: set[uuid.UUID] = set()  # the bays whose last look failed

    def look_at_all(self, now: datetime, *, just_connected: bool = False) -> list[Sign]:
        with unit_of_work(self._engine) as db:
            bays = db.scalars(select(m.BayState.bay_id).order_by(m.BayState.bay_id))
            every_bay = bays.all()
        return self.look_at(every_bay, now, just_connected=just_connected)

    def look_at(
        self, bays: Iterable[uuid.UUID], now: datetime, *, just_connected: bool = False
    ) -> list[Sign]:
        """The signs that changed. Raises only when the database is away."""
        changed: list[Sign] = []
        for bay_id in bays:
            try:
                sign = _look(self._engine, bay_id, now)
                self._failed.discard(bay_id)
            except OperationalError:
                raise
            except Exception:
                log.exception("Bay %s could not be worked out.", bay_id)
                # In doubt never green. Once may be an accident, unless the saved sign is old.
                twice = bay_id in self._failed
                self._failed.add(bay_id)
                if not twice and not just_connected:
                    continue
                sign = _distrust(self._engine, bay_id, now)
            if sign:
                changed.append(sign)
        return changed

    def signs(self) -> list[Sign]:
        """The saved sign of every bay."""
        with unit_of_work(self._engine) as db:
            return [_sign(db, row) for row in db.scalars(select(m.BayState))]


def _look(engine: Engine, bay_id: uuid.UUID, now: datetime) -> Sign | None:
    """The new sign, or None when nothing about it changed."""
    with unit_of_work(engine) as db:
        row = _locked(db, bay_id)
        decision = decide(load_facts(db, bay_id), now)
        _save_alerts(db, row, decision, now)
        return _save_sign(db, row, decision, now)


def _distrust(engine: Engine, bay_id: uuid.UUID, now: datetime) -> Sign | None:
    """Blue, because we do not know better. Its open alerts stay: nothing new was found out."""
    with unit_of_work(engine) as db:
        row = _locked(db, bay_id)
        unknown = replace(
            _saved(row), state="unknown", booking_id=None, source="sensor"
        )
        return _save_sign(db, row, unknown, now)


def _locked(db: Session, bay_id: uuid.UUID) -> m.BayState:
    """Nobody else can work on this bay until we are done."""
    query = select(m.BayState).where(m.BayState.bay_id == bay_id).with_for_update()
    return db.scalars(query).one()


def _saved(row: m.BayState) -> Decision:
    return Decision(
        cast("State", row.state),
        occupied=row.occupied,
        booking_id=str(row.reservation_id) if row.reservation_id else None,
        overstay=row.overstay,
        source=cast("Source | None", row.source),
    )


def _save_sign(
    db: Session, row: m.BayState, decision: Decision, now: datetime
) -> Sign | None:
    if Changed() not in effects(_saved(row), decision):
        return None
    row.state = decision.state
    row.occupied = decision.occupied
    row.overstay = decision.overstay
    row.reservation_id = uuid.UUID(decision.booking_id) if decision.booking_id else None
    row.source = decision.source
    row.since = now
    row.sv += 1
    return _sign(db, row)


def _save_alerts(
    db: Session, row: m.BayState, decision: Decision, now: datetime
) -> None:
    """An alert line runs from the look that first has it to the look that no longer has it."""
    query = select(m.Alert).where(
        m.Alert.bay_id == row.bay_id, m.Alert.ended_at.is_(None)
    )
    still_open = {
        (line.kind, str(line.reservation_id)): line for line in db.scalars(query)
    }
    found = {(alert.kind, alert.booking_id) for alert in decision.alerts}
    for key, line in still_open.items():
        if key not in found:
            line.ended_at = now
    for kind, booking_id in sorted(found - set(still_open)):
        db.add(
            m.Alert(
                tenant_id=row.tenant_id,
                bay_id=row.bay_id,
                kind=kind,
                reservation_id=uuid.UUID(booking_id),
                began_at=now,
            )
        )


def _sign(db: Session, row: m.BayState) -> Sign:
    lot_id = db.scalars(select(m.Bay.lot_id).where(m.Bay.id == row.bay_id)).one()
    return Sign(lot_id, row.bay_id, cast("State", row.state), row.since, row.sv)
