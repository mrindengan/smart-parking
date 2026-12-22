"""Rule A2: the status is "ok" only when the database AND the broker are connected.

Pattern file: every rule test is one table of cases (WHEN, THEN), run by one test function.
"""

from typing import Literal

import pytest

from app.obs.health import health_status

CASES: list[tuple[bool, bool, Literal["ok", "degraded"]]] = [
    # db,    broker, expected status
    (True, True, "ok"),
    (True, False, "degraded"),
    (False, True, "degraded"),
    (False, False, "degraded"),
]


@pytest.mark.parametrize(("db", "broker", "expected"), CASES)
def test_status_is_ok_only_when_db_and_broker_are_connected(
    db: bool, broker: bool, expected: str
) -> None:
    assert health_status(db=db, broker=broker) == expected
