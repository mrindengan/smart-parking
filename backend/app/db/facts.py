"""From rows to the facts of one bay.

Pattern file for reading rows into the plain facts of a rule: the rule never sees the database.
"""

import uuid
from datetime import datetime
from typing import cast

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db import models as m
from app.domain.state_machine import Booking, CheckIn, Facts, Method, Reading


def load_facts(db: Session, bay_id: uuid.UUID) -> Facts:
    """Everything that `decide` must know about this bay."""
    bookings = _bookings(db, bay_id)
    return Facts(
        readings=_readings(db, bay_id),
        bookings=bookings,
        check_ins=_check_ins(db, bay_id, {booking.id for booking in bookings}),
        last_heard_at=_last_heard_at(db, bay_id),
    )


def _readings(db: Session, bay_id: uuid.UUID) -> tuple[Reading, ...]:
    line = m.OccupancyEvent
    query = (
        select(line)
        .where(line.bay_id == bay_id, line.source == "sensor")
        # At the same moment, the one that was written last is the last one.
        .order_by(line.occurred_at, line.received_at, line.id)
    )
    return tuple(
        Reading(row.occurred_at, row.received_at, row.occupied, row.time_known)
        for row in db.scalars(query)
    )


def _bookings(db: Session, bay_id: uuid.UUID) -> tuple[Booking, ...]:
    """Only those of this bay: `decide` takes every booking in the list as one of this bay."""
    query = select(m.Reservation).where(
        m.Reservation.bay_id == bay_id,
        or_(m.ACTIVE_BOOKING, m.Reservation.over_at.is_not(None)),
    )
    return tuple(
        Booking(str(row.id), row.starts_at, row.ends_at, row.created_at, row.over_at)
        for row in db.scalars(query)
    )


def _check_ins(
    db: Session, bay_id: uuid.UUID, of_this_bay: set[str]
) -> tuple[CheckIn, ...]:
    """Also those of drivers who booked another bay and stand here."""
    query = (
        select(m.CheckIn, m.Reservation.bay_id)
        .join(m.Reservation, m.Reservation.id == m.CheckIn.reservation_id)
        .where(m.CheckIn.bay_id == bay_id, m.CheckIn.kind == "in")
        .order_by(m.CheckIn.at, m.CheckIn.id)
    )
    return tuple(
        CheckIn(
            str(row.reservation_id),
            for_this_bay=booked == bay_id,
            at=row.at,
            method=cast("Method", row.method),
        )
        for row, booked in db.execute(query)
        if booked != bay_id or str(row.reservation_id) in of_this_bay
    )


def _last_heard_at(db: Session, bay_id: uuid.UUID) -> datetime | None:
    query = (
        select(func.max(m.DeviceMessage.received_at))
        .join(m.DeviceBay, m.DeviceBay.device_id == m.DeviceMessage.device_id)
        .where(
            m.DeviceBay.bay_id == bay_id,
            m.DeviceBay.function == "sense",
            m.DeviceMessage.counts,
        )
    )
    return db.scalar(query)
