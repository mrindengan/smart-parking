"""Rule A: the health check tells the truth (examples A1, A4, A5).

Pattern file: every API test asks for the `client` fixture. It makes a new app with create_app()
for each test, so no test depends on another, and it uses `with` so that the app's startup and
shutdown code runs, as it does in the real program (slice 2 adds that code).
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.engine import URL

from app.main import create_app
from app.settings import Settings

# Port 1: nothing listens there, so these tests need no Postgres and no backend/.env.
NOTHING_ANSWERS = "postgresql+psycopg://postgres:x@127.0.0.1:1/smart_parking"
# Otherwise the answer would depend on whether Mosquitto happens to run.
NOBODY_LISTENS = 1
# The 5000 makes Postgres wait until each connection has really ended.
END_EVERY_OTHER_CONNECTION = (
    "SELECT pg_terminate_backend(pid, 5000) FROM pg_stat_activity "
    "WHERE datname = current_database() AND backend_type = 'client backend' "
    "AND pid <> pg_backend_pid()"
)


@pytest.fixture
def client() -> Iterator[TestClient]:
    settings = Settings(database_url=NOTHING_ANSWERS, mqtt_port=NOBODY_LISTENS)
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
def client_with_database(database_url: URL) -> Iterator[TestClient]:
    address = database_url.render_as_string(hide_password=False)
    settings = Settings(database_url=address, mqtt_port=NOBODY_LISTENS)
    with TestClient(create_app(settings)) as client:
        yield client


def test_a8_after_a_database_restart_the_next_call_still_says_true(
    client_with_database: TestClient, engine: Engine
) -> None:
    assert client_with_database.get("/healthz").json()["db"] is True
    # What a restart does to the connections the app keeps for reuse: Postgres ends them.
    with engine.connect() as db:
        db.execute(text(END_EVERY_OTHER_CONNECTION))

    assert client_with_database.get("/healthz").json()["db"] is True


def test_a6_a_reachable_database_gives_db_true(
    client_with_database: TestClient,
) -> None:
    response = client_with_database.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "db": True,
        "broker": False,
        "last_event_age_s": None,
    }


def test_a1_nothing_connected_gives_degraded(client: TestClient) -> None:
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "db": False,
        "broker": False,
        "last_event_age_s": None,
    }


def test_a4_unknown_address_gives_404(client: TestClient) -> None:
    assert client.get("/nope").status_code == 404
    # The API keeps running: the next call still works.
    assert client.get("/healthz").status_code == 200


def test_a5_health_check_has_no_version_prefix(client: TestClient) -> None:
    assert client.get("/v1/healthz").status_code == 404
