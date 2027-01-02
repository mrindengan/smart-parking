"""sensor messages

Revision ID: 0002
Revises: 0001
Create Date: 2027-01-02 17:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOW = sa.text("now()")
TIME = sa.DateTime(timezone=True)


def upgrade() -> None:
    _diary()
    op.create_index(
        "uq_device_bay_sensing",
        "device_bay",
        ["bay_id"],
        unique=True,
        postgresql_where=sa.text("function = 'sense'"),
    )
    op.add_column("reservation", sa.Column("over_at", TIME, nullable=True))
    op.create_check_constraint(
        op.f("ck_reservation_over_at"),
        "reservation",
        "over_at IS NULL OR status NOT IN ('pending', 'active')",
    )
    _device_message()
    _alert()
    op.create_table(
        "server_run",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("started_at", TIME, nullable=False),
        sa.Column("alive_at", TIME, nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_server_run")),
    )


def _diary() -> None:
    # First without a default, so that the old rows can be told from new ones and filled in.
    op.add_column("occupancy_event", sa.Column("occurred_at", TIME, nullable=True))
    op.execute(
        "UPDATE occupancy_event SET occurred_at = coalesce(device_ts, received_at)"
    )
    op.alter_column(
        "occupancy_event", "occurred_at", nullable=False, server_default=NOW
    )
    op.add_column(
        "occupancy_event",
        sa.Column(
            "time_known", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
    )
    op.add_column("occupancy_event", sa.Column("boot_id", sa.Text(), nullable=True))
    op.add_column(
        "occupancy_event", sa.Column("uptime_s", sa.BigInteger(), nullable=True)
    )
    op.add_column("occupancy_event", sa.Column("origin", sa.Text(), nullable=True))
    op.create_check_constraint(
        op.f("ck_occupancy_event_origin_words"),
        "occupancy_event",
        "origin IN ('change', 'heartbeat', 'repair')",
    )
    op.create_check_constraint(
        op.f("ck_occupancy_event_change_complete"),
        "occupancy_event",
        "origin <> 'change' OR (device_id IS NOT NULL AND boot_id IS NOT NULL "
        "AND device_seq IS NOT NULL AND device_ts IS NOT NULL)",
    )
    op.create_index(
        "uq_occupancy_event_change",
        "occupancy_event",
        ["device_id", "boot_id", "device_seq"],
        unique=True,
        postgresql_where=sa.text("origin = 'change'"),
    )
    op.drop_index(
        op.f("ix_occupancy_event_bay_id_received_at"), table_name="occupancy_event"
    )
    op.create_index(
        op.f("ix_occupancy_event_bay_id_occurred_at"),
        "occupancy_event",
        ["bay_id", "occurred_at"],
    )


def _device_message() -> None:
    op.create_table(
        "device_message",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("device_id", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("boot_id", sa.Text(), nullable=False),
        sa.Column("counts", sa.Boolean(), nullable=False),
        sa.Column("device_seq", sa.BigInteger(), nullable=True),
        sa.Column("device_ts", TIME, nullable=False),
        sa.Column("uptime_s", sa.BigInteger(), nullable=True),
        sa.Column("received_at", TIME, server_default=NOW, nullable=False),
        sa.Column(
            "payload",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("created_at", TIME, server_default=NOW, nullable=False),
        sa.CheckConstraint(
            "kind IN ('heartbeat', 'status')", name=op.f("ck_device_message_kind_words")
        ),
        sa.ForeignKeyConstraint(
            ["device_id", "tenant_id"],
            ["device.id", "device.tenant_id"],
            name=op.f("fk_device_message_device_id_tenant_id_device"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_device_message")),
    )
    op.create_index(
        op.f("ix_device_message_device_id_received_at"),
        "device_message",
        ["device_id", "received_at"],
    )


def _alert() -> None:
    op.create_table(
        "alert",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("bay_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("reservation_id", sa.Uuid(), nullable=False),
        sa.Column("began_at", TIME, nullable=False),
        sa.Column("ended_at", TIME, nullable=True),
        sa.Column("updated_at", TIME, server_default=NOW, nullable=False),
        sa.Column("created_at", TIME, server_default=NOW, nullable=False),
        sa.CheckConstraint("ended_at >= began_at", name=op.f("ck_alert_times")),
        sa.CheckConstraint(
            "kind IN ('unverified', 'wrong_bay', 'overstay', 'check_sensor', "
            "'booked_bay_closed')",
            name=op.f("ck_alert_kind_words"),
        ),
        sa.ForeignKeyConstraint(
            ["bay_id", "tenant_id"],
            ["bay.id", "bay.tenant_id"],
            name=op.f("fk_alert_bay_id_tenant_id_bay"),
        ),
        sa.ForeignKeyConstraint(
            ["reservation_id", "tenant_id"],
            ["reservation.id", "reservation.tenant_id"],
            name=op.f("fk_alert_reservation_id_tenant_id_reservation"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_alert")),
    )
    op.create_index(op.f("ix_alert_bay_id_tenant_id"), "alert", ["bay_id", "tenant_id"])
    op.create_index(
        op.f("ix_alert_reservation_id_tenant_id"),
        "alert",
        ["reservation_id", "tenant_id"],
    )
    op.create_index(
        "uq_alert_open",
        "alert",
        ["bay_id", "kind", "reservation_id"],
        unique=True,
        postgresql_where=sa.text("ended_at IS NULL"),
    )


def downgrade() -> None:
    for table in ("server_run", "alert", "device_message"):
        op.drop_table(table)
    # A column takes its rules and indexes with it.
    op.drop_column("reservation", "over_at")
    op.drop_index("uq_device_bay_sensing", table_name="device_bay")
    for column in ("origin", "uptime_s", "boot_id", "time_known", "occurred_at"):
        op.drop_column("occupancy_event", column)
    op.create_index(
        op.f("ix_occupancy_event_bay_id_received_at"),
        "occupancy_event",
        ["bay_id", "received_at"],
    )
