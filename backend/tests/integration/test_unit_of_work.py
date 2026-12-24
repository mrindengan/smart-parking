"""Rule U: one action, one transaction (examples U1 and U2)."""

import uuid

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.exc import IntegrityError

from app.db.models import Lot, Tenant
from app.db.session import unit_of_work


def saved_tenants(engine: Engine) -> int:
    """What another connection, such as the next request, can see."""
    with engine.connect() as db:
        return db.execute(select(func.count()).select_from(Tenant)).scalar_one()


def test_u1_when_one_step_breaks_a_rule_nothing_is_saved(engine: Engine) -> None:
    with pytest.raises(IntegrityError), unit_of_work(engine) as db:
        db.add(Tenant(name="step 1, a valid row"))
        db.flush()  # step 1 has reached the database
        db.add(Lot(tenant_id=uuid.uuid4(), name="step 2", timezone="UTC"))

    assert saved_tenants(engine) == 0


def test_u2_everything_is_saved_together_when_the_block_ends(engine: Engine) -> None:
    first = Tenant(name="first")
    with unit_of_work(engine) as db:
        db.add(first)
        db.flush()
        db.add(Tenant(name="second"))
        assert saved_tenants(engine) == 0  # nobody else sees half an action

    assert saved_tenants(engine) == 2
    assert first.name == "first"  # still readable after the block
