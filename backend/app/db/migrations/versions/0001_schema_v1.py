"""schema v1

Revision ID: 0001
Revises:
Create Date: 2026-12-24 14:48:03.216277

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Lets one rule compare an id for equality and a time range for overlap.
    op.execute("CREATE EXTENSION btree_gist")
    op.create_table(
        "app_user",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column(
            "is_platform_admin",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_app_user")),
    )
    op.create_index(
        "uq_app_user_email",
        "app_user",
        [sa.text("lower(email)")],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "tenant",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column(
            "settings",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tenant")),
    )
    op.create_table(
        "audit_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Text(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("target_type", sa.Text(), nullable=False),
        sa.Column("target_id", sa.Text(), nullable=False),
        sa.Column("before", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("after", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"], name=op.f("fk_audit_log_tenant_id_tenant")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_log")),
    )
    op.create_index(
        op.f("ix_audit_log_tenant_id"), "audit_log", ["tenant_id"], unique=False
    )
    op.create_table(
        "lot",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("timezone", sa.Text(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["tenant.id"], name=op.f("fk_lot_tenant_id_tenant")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lot")),
        sa.UniqueConstraint("id", "tenant_id", name=op.f("uq_lot_id_tenant_id")),
    )
    op.create_index(op.f("ix_lot_tenant_id"), "lot", ["tenant_id"], unique=False)
    op.create_table(
        "tenant_operator",
        sa.Column("user_id", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('owner', 'staff')", name=op.f("ck_tenant_operator_role_words")
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenant.id"],
            name=op.f("fk_tenant_operator_tenant_id_tenant"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app_user.id"],
            name=op.f("fk_tenant_operator_user_id_app_user"),
        ),
        sa.PrimaryKeyConstraint(
            "user_id", "tenant_id", name=op.f("pk_tenant_operator")
        ),
    )
    op.create_index(
        op.f("ix_tenant_operator_tenant_id"),
        "tenant_operator",
        ["tenant_id"],
        unique=False,
    )
    op.create_table(
        "vehicle",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Text(), nullable=False),
        sa.Column("plate", sa.Text(), nullable=False),
        sa.Column("plate_display", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("colour", sa.Text(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind IN ('car', 'motorcycle')", name=op.f("ck_vehicle_kind_words")
        ),
        sa.CheckConstraint(
            r"plate <> '' AND plate = upper(plate) AND plate !~ '[\s-]'",
            name=op.f("ck_vehicle_plate_normalised"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"],
            ["app_user.id"],
            name=op.f("fk_vehicle_owner_user_id_app_user"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vehicle")),
    )
    op.create_index(
        op.f("ix_vehicle_owner_user_id"), "vehicle", ["owner_user_id"], unique=False
    )
    op.create_index(
        "uq_vehicle_plate",
        "vehicle",
        ["plate"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_table(
        "bay",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("lot_id", sa.Uuid(), nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind IN ('car', 'motorcycle', 'disabled')", name=op.f("ck_bay_kind_words")
        ),
        sa.ForeignKeyConstraint(
            ["lot_id", "tenant_id"],
            ["lot.id", "lot.tenant_id"],
            name=op.f("fk_bay_lot_id_tenant_id_lot"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_bay")),
        sa.UniqueConstraint("id", "tenant_id", name=op.f("uq_bay_id_tenant_id")),
        sa.UniqueConstraint("lot_id", "label", name=op.f("uq_bay_lot_id_label")),
    )
    op.create_table(
        "device",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("lot_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("firmware_version", sa.Text(), nullable=True),
        sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('sensor', 'indicator', 'both')", name=op.f("ck_device_role_words")
        ),
        sa.CheckConstraint(
            "status IN ('provisioned', 'online', 'offline', 'disabled')",
            name=op.f("ck_device_status_words"),
        ),
        sa.ForeignKeyConstraint(
            ["lot_id", "tenant_id"],
            ["lot.id", "lot.tenant_id"],
            name=op.f("fk_device_lot_id_tenant_id_lot"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_device")),
        sa.UniqueConstraint("id", "tenant_id", name=op.f("uq_device_id_tenant_id")),
    )
    op.create_index(
        op.f("ix_device_lot_id_tenant_id"),
        "device",
        ["lot_id", "tenant_id"],
        unique=False,
    )
    op.create_table(
        "device_bay",
        sa.Column("device_id", sa.Text(), nullable=False),
        sa.Column("channel", sa.SmallInteger(), nullable=False),
        sa.Column("function", sa.Text(), nullable=False),
        sa.Column("bay_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "function IN ('sense', 'indicate')",
            name=op.f("ck_device_bay_function_words"),
        ),
        sa.CheckConstraint(
            "channel BETWEEN 0 AND 7", name=op.f("ck_device_bay_channel_range")
        ),
        sa.ForeignKeyConstraint(
            ["bay_id", "tenant_id"],
            ["bay.id", "bay.tenant_id"],
            name=op.f("fk_device_bay_bay_id_tenant_id_bay"),
        ),
        sa.ForeignKeyConstraint(
            ["device_id", "tenant_id"],
            ["device.id", "device.tenant_id"],
            name=op.f("fk_device_bay_device_id_tenant_id_device"),
        ),
        sa.PrimaryKeyConstraint(
            "device_id", "channel", "function", name=op.f("pk_device_bay")
        ),
    )
    op.create_index(
        op.f("ix_device_bay_bay_id_tenant_id"),
        "device_bay",
        ["bay_id", "tenant_id"],
        unique=False,
    )
    op.create_table(
        "occupancy_event",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("bay_id", sa.Uuid(), nullable=False),
        sa.Column("occupied", sa.Boolean(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("device_id", sa.Text(), nullable=True),
        sa.Column("device_seq", sa.BigInteger(), nullable=True),
        sa.Column("actor_user_id", sa.Text(), nullable=True),
        sa.Column("device_ts", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "payload",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "source IN ('sensor', 'camera', 'manual', 'reservation')",
            name=op.f("ck_occupancy_event_source_words"),
        ),
        sa.ForeignKeyConstraint(
            ["bay_id", "tenant_id"],
            ["bay.id", "bay.tenant_id"],
            name=op.f("fk_occupancy_event_bay_id_tenant_id_bay"),
        ),
        sa.ForeignKeyConstraint(
            ["device_id", "tenant_id"],
            ["device.id", "device.tenant_id"],
            name=op.f("fk_occupancy_event_device_id_tenant_id_device"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_occupancy_event")),
    )
    op.create_index(
        op.f("ix_occupancy_event_bay_id_received_at"),
        "occupancy_event",
        ["bay_id", "received_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_occupancy_event_device_id_tenant_id"),
        "occupancy_event",
        ["device_id", "tenant_id"],
        unique=False,
    )
    op.create_table(
        "reservation",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("bay_id", sa.Uuid(), nullable=False),
        sa.Column("vehicle_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Text(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("blocked_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        postgresql.ExcludeConstraint(
            (sa.column("bay_id"), "="),
            (sa.text("tstzrange(starts_at, blocked_until, '[)')"), "&&"),
            where=sa.text("status IN ('pending', 'active')"),
            using="gist",
            name="ex_reservation_bay_overlap",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'active', 'completed', 'cancelled', 'missed', 'expired')",
            name=op.f("ck_reservation_status_words"),
        ),
        sa.CheckConstraint(
            "starts_at < ends_at AND ends_at <= blocked_until",
            name=op.f("ck_reservation_times"),
        ),
        sa.ForeignKeyConstraint(
            ["bay_id", "tenant_id"],
            ["bay.id", "bay.tenant_id"],
            name=op.f("fk_reservation_bay_id_tenant_id_bay"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["app_user.id"], name=op.f("fk_reservation_user_id_app_user")
        ),
        sa.ForeignKeyConstraint(
            ["vehicle_id"],
            ["vehicle.id"],
            name=op.f("fk_reservation_vehicle_id_vehicle"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reservation")),
        sa.UniqueConstraint(
            "id", "tenant_id", name=op.f("uq_reservation_id_tenant_id")
        ),
    )
    op.create_index(
        op.f("ix_reservation_bay_id_tenant_id"),
        "reservation",
        ["bay_id", "tenant_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_reservation_user_id"), "reservation", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_reservation_vehicle_id"), "reservation", ["vehicle_id"], unique=False
    )
    op.create_index(
        "uq_reservation_active_vehicle",
        "reservation",
        ["vehicle_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('pending', 'active')"),
    )
    op.create_table(
        "bay_state",
        sa.Column("bay_id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("occupied", sa.Boolean(), nullable=True),
        sa.Column(
            "overstay", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("reservation_id", sa.Uuid(), nullable=True),
        sa.Column(
            "since",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("source", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Double(), nullable=True),
        sa.Column("sv", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "source IN ('sensor', 'camera', 'manual', 'reservation')",
            name=op.f("ck_bay_state_source_words"),
        ),
        sa.CheckConstraint(
            "state IN ('free', 'reserved_empty', 'occupied_verified', 'occupied_unverified', 'wrong_bay', 'unknown')",
            name=op.f("ck_bay_state_state_words"),
        ),
        sa.CheckConstraint(
            "confidence BETWEEN 0 AND 1", name=op.f("ck_bay_state_confidence_range")
        ),
        sa.ForeignKeyConstraint(
            ["bay_id", "tenant_id"],
            ["bay.id", "bay.tenant_id"],
            name=op.f("fk_bay_state_bay_id_tenant_id_bay"),
        ),
        sa.ForeignKeyConstraint(
            ["reservation_id", "tenant_id"],
            ["reservation.id", "reservation.tenant_id"],
            name=op.f("fk_bay_state_reservation_id_tenant_id_reservation"),
        ),
        sa.PrimaryKeyConstraint("bay_id", name=op.f("pk_bay_state")),
    )
    op.create_index(
        op.f("ix_bay_state_reservation_id_tenant_id"),
        "bay_state",
        ["reservation_id", "tenant_id"],
        unique=False,
    )
    op.create_table(
        "check_in",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("reservation_id", sa.Uuid(), nullable=False),
        sa.Column("bay_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("method", sa.Text(), nullable=False),
        sa.Column(
            "at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "kind IN ('in', 'out')", name=op.f("ck_check_in_kind_words")
        ),
        sa.CheckConstraint(
            "method IN ('qr', 'app', 'staff')", name=op.f("ck_check_in_method_words")
        ),
        sa.ForeignKeyConstraint(
            ["bay_id", "tenant_id"],
            ["bay.id", "bay.tenant_id"],
            name=op.f("fk_check_in_bay_id_tenant_id_bay"),
        ),
        sa.ForeignKeyConstraint(
            ["reservation_id", "tenant_id"],
            ["reservation.id", "reservation.tenant_id"],
            name=op.f("fk_check_in_reservation_id_tenant_id_reservation"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_check_in")),
    )
    op.create_index(
        op.f("ix_check_in_bay_id_tenant_id"),
        "check_in",
        ["bay_id", "tenant_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_check_in_reservation_id_tenant_id"),
        "check_in",
        ["reservation_id", "tenant_id"],
        unique=False,
    )


def downgrade() -> None:
    # Children before the tables they point to. A table takes its indexes and rules with it.
    for table in (
        "check_in",
        "bay_state",
        "reservation",
        "occupancy_event",
        "device_bay",
        "device",
        "bay",
        "vehicle",
        "tenant_operator",
        "lot",
        "audit_log",
        "tenant",
        "app_user",
    ):
        op.drop_table(table)
    op.execute("DROP EXTENSION btree_gist")
