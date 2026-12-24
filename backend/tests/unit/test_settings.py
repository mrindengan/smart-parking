"""Rule C: configuration (examples C1, C3, C4, C5).

Each test points Settings at its own .env file, so no test depends on backend/.env.
"""

import traceback
from collections.abc import Callable
from pathlib import Path

import pytest

from app.settings import Settings, load_settings

BACKEND = Path(__file__).resolve().parents[2]
SECRET = "s3cretPassw0rd"

UNUSABLE_ADDRESSES = [
    pytest.param(
        f"postgresql+psycopg://postgres:{SECRET}@127.0.0.1/smart_parking", id="no port"
    ),
    pytest.param(f"not an address {SECRET}", id="not an address"),
    pytest.param(
        f"postgresql+psycopg://postgres:{SECRET}@127.0.0.1:abc/x",
        id="port not a number",
    ),
]


@pytest.fixture
def dotenv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    """Replace the environment and backend/.env with a file of the test's own."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    path = tmp_path / ".env"
    monkeypatch.setitem(Settings.model_config, "env_file", path)

    def write(content: str) -> None:
        path.write_text(content, encoding="utf-8")

    return write


def test_c1_a_missing_address_stops_with_a_message_that_says_what_to_do(
    dotenv: Callable[[str], None],
) -> None:
    dotenv("POSTGRES_PASSWORD=x\n")

    with pytest.raises(SystemExit) as stopped:
        load_settings()

    assert "DATABASE_URL" in str(stopped.value)
    assert ".env.example" in str(stopped.value)


@pytest.mark.parametrize("address", UNUSABLE_ADDRESSES)
def test_c3_c4_an_unusable_address_is_refused_without_showing_it(
    dotenv: Callable[[str], None], address: str
) -> None:
    dotenv(f"DATABASE_URL={address}\n")

    with pytest.raises(SystemExit) as stopped:
        load_settings()

    assert "port" in str(stopped.value)
    assert SECRET not in "".join(traceback.format_exception(stopped.value))


def test_c3_other_lines_are_ignored_and_the_password_is_filled_in(
    dotenv: Callable[[str], None],
) -> None:
    dotenv(
        f"POSTGRES_PASSWORD={SECRET}\n"
        "DATABASE_URL=postgresql+psycopg://postgres:${POSTGRES_PASSWORD}"
        "@127.0.0.1:5433/smart_parking\n"
    )

    settings = load_settings()

    assert settings.database_url == (
        f"postgresql+psycopg://postgres:{SECRET}@127.0.0.1:5433/smart_parking"
    )
    assert SECRET not in repr(settings)


def test_c5_the_env_file_is_found_from_the_code_not_from_the_current_folder() -> None:
    assert Settings.model_config.get("env_file") == BACKEND / ".env"
