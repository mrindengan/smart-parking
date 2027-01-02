"""Step 1 of every message: write it in the diary (SPEC m1-04, section 4.1).

First write it down, then think. Nothing here decides what a sign shows.
"""

import json
import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy import Engine, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db import models as m
from app.db.session import unit_of_work
from app.mqtt.messages import (
    DeviceTopic,
    Heartbeat,
    Occupancy,
    Refused,
    Status,
    read,
)

log = logging.getLogger(__name__)


class Ingest:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine
        self._refused = 0

    def record(self, topic: str, payload: bytes, now: datetime) -> list[uuid.UUID]:
        """Save one message. Returns the bays to look at, none when the message is no use.

        Raises only when the database is away: then the message must come again. Any other failure
        would come back with every copy, and one bad message would stop the whole lot (M13).
        """
        try:
            where, message = read(topic, payload)
            with unit_of_work(self._engine) as db:
                return _write(db, where, message, json.loads(payload), now)
        except Refused as refused:
            self._refused += 1
            log.warning(
                "Message thrown away (number %d since the start), topic %r: %s",
                self._refused,
                topic,
                refused,
            )
        except OperationalError:
            raise
        except Exception:
            log.exception("Message not saved, topic %r: %r", topic, payload)
        return []


def _write(
    db: Session,
    where: DeviceTopic,
    message: Occupancy | Heartbeat | Status,
    payload: dict[str, object],
    now: datetime,
) -> list[uuid.UUID]:
    device = _known(db, where)
    bays = _bays_it_watches(db, device)
    came_with = {
        "tenant_id": device.tenant_id,
        "device_id": device.id,
        "boot_id": message.boot_id,
        "device_ts": datetime.fromtimestamp(message.ts, UTC),
        "uptime_s": message.uptime_s,
        "received_at": now,
    }
    if isinstance(message, Occupancy):
        if message.ch not in bays:
            raise Refused(f"channel {message.ch} of {device.id} has no bay")
        change = insert(m.OccupancyEvent).values(
            **came_with,
            bay_id=bays[message.ch],
            occupied=message.occupied,
            source="sensor",
            origin="change",
            device_seq=message.seq,
            occurred_at=now,
            payload=payload,
        )
        # The broker promises that a message arrives, not that it arrives once.
        db.execute(
            change.on_conflict_do_nothing(
                index_elements=["device_id", "boot_id", "device_seq"],
                index_where=text("origin = 'change'"),
            )
        )
        return [bays[message.ch]]

    is_heartbeat = isinstance(message, Heartbeat)
    db.add(
        m.DeviceMessage(
            **came_with,
            kind=where.kind,
            counts=is_heartbeat,
            device_seq=message.seq if is_heartbeat else None,
            payload=payload,
        )
    )
    if not is_heartbeat:
        return []
    for channel, seen in enumerate(message.occ):
        # What a sensor sees when it starts is not a change, so only its heartbeat can tell us.
        if channel in bays and _last_start(db, bays[channel]) != message.boot_id:
            db.add(
                m.OccupancyEvent(
                    **came_with,
                    bay_id=bays[channel],
                    occupied=bool(seen),
                    source="sensor",
                    origin="heartbeat",
                    device_seq=message.seq,
                    occurred_at=now,
                    time_known=False,
                )
            )
    return list(bays.values())


def _known(db: Session, where: DeviceTopic) -> m.Device:
    device = db.get(m.Device, where.device_id)
    if device is None:
        raise Refused(f"we do not know the device {where.device_id!r}")
    if device.status == "disabled":
        raise Refused(f"{device.id} is switched off")
    if str(device.lot_id) != where.lot_id:
        raise Refused(f"{device.id} belongs to another lot")
    return device


def _bays_it_watches(db: Session, device: m.Device) -> dict[int, uuid.UUID]:
    """Channel to bay."""
    query = select(m.DeviceBay).where(
        m.DeviceBay.device_id == device.id, m.DeviceBay.function == "sense"
    )
    return {row.channel: row.bay_id for row in db.scalars(query)}


def _last_start(db: Session, bay_id: uuid.UUID) -> str | None:
    """The start number in the last line of this bay."""
    line = m.OccupancyEvent
    query = (
        select(line.boot_id)
        .where(line.bay_id == bay_id, line.source == "sensor")
        .order_by(line.occurred_at.desc(), line.received_at.desc(), line.id.desc())
        .limit(1)
    )
    return db.scalar(query)
