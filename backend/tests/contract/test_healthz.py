"""Rule A: the health check tells the truth (examples A1, A4, A5).

Pattern file: every API test asks for the `client` fixture. It makes a new app with create_app()
for each test, so no test depends on another, and it uses `with` so that the app's startup and
shutdown code runs, as it does in the real program (slice 2 adds that code).
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as client:
        yield client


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
