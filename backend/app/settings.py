"""Settings from the environment or backend/.env (rule C).

Pattern file: every setting is a field here and is read through load_settings(), the only place
that builds Settings. No setting value is ever printed, because one of them holds a password.
"""

from pathlib import Path

from pydantic import Field, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

# Built from this file's own location, so it is found from any current folder.
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"

UNUSABLE = (
    "DATABASE_URL is missing or not usable. It must be a database address with a port. "
    "Set it in backend/.env (see backend/.env.example)."
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    # repr=False: printing the object must not show the password.
    database_url: str = Field(repr=False)
    # The MQTT broker.
    mqtt_host: str = "127.0.0.1"
    mqtt_port: int = Field(default=1883, ge=1, le=65535)

    @field_validator("database_url")
    @classmethod
    def _address_with_a_port(cls, value: str) -> str:
        try:
            port = make_url(value).port
        except ArgumentError:
            raise ValueError("not a database address") from None
        # Without a port the driver would use 5432, where another Postgres may run.
        if port is None:
            raise ValueError("no port")
        return value


def load_settings() -> Settings:
    try:
        return Settings()  # pyright: ignore[reportCallIssue]  # why: the value comes from the environment
    except ValidationError as error:
        # Pydantic's own message shows the values, so it is dropped, not passed on.
        wrong = {str(problem["loc"][0]).upper() for problem in error.errors()}
        if "DATABASE_URL" in wrong:
            raise SystemExit(UNUSABLE) from None
        names = ", ".join(sorted(wrong))
        raise SystemExit(f"Not usable: {names}. Set it in backend/.env.") from None
