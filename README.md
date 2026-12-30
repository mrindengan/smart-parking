# Smart Parking v2

An IoT smart-parking system for one real lot of about 20 bays. ESP32-S3 sensor and indicator nodes send bay states over MQTT to a FastAPI + Postgres backend, which feeds a Flutter driver app (Android) and an operator console (Flutter Web).

> **Status (December 2026): planning is done, building is starting.**
> The requirements, architecture, interface contracts and 13 decision records are written, and milestone 1 (one bay, end to end, no hardware) is planned in 11 slices. Slices 1 and 2 of milestone 1 are built: a backend with a health check, the database (13 tables, built by a migration, that refuse bad rows such as a double booking), a one-command local start and a CI check. It cannot book or park anything yet: no API for that exists.
>
> **v1**, my 2025 capstone (a Flutter app), is no longer in this folder. It is archived on branch [`v1`](https://github.com/mrindengan/smart-parking/tree/v1) and tag `v1.0-capstone`, with its own README.

## Where to look

| What | Where |
|---|---|
| Index of all documentation | [`docs/README.md`](docs/README.md) |
| Why each choice was made (ADRs) | [`docs/decisions.md`](docs/decisions.md) |
| What gets built first | [`docs/milestone-1.md`](docs/milestone-1.md) |
| How it is built with Claude Code, and the Git rules | [`docs/process/`](docs/process/), [`CLAUDE.md`](CLAUDE.md) |

## Run it

Needs Docker Desktop and [uv](https://docs.astral.sh/uv/). This starts the backend, the database and the message broker on your own computer only (every port is published on `127.0.0.1`).

```
cd backend
cp .env.example .env                    # then open .env: type a password (letters and digits) after POSTGRES_PASSWORD=
docker compose up -d --build
uv run python -m alembic upgrade head   # builds the tables (on the first start, give Postgres a few seconds)
uv run python -m tools.seed             # fills the test lot
```

Then open <http://localhost:8000/healthz>. You should see `"db": true` and `"status": "degraded"`: the database answers, and the API says honestly that the message broker is not connected to it yet.

- **Windows with Smart App Control:** it blocks the compiled library of the Postgres driver. Run `setx PSYCOPG_IMPL python` once and restart your terminal; the driver then uses the `libpq` of an installed PostgreSQL, whose `bin` folder must be on `PATH`.

- **Compose says `POSTGRES_PASSWORD` is missing?** `.env` is missing or the password is empty.
- **Changing the password later:** Postgres keeps the password it was first started with, inside its data volume. Editing `.env` afterwards does nothing until the volume is deleted (`docker compose down -v` deletes the database too).
- **Daily work:** `docker compose up -d postgres mosquitto`, then `uv run python -m uvicorn app.main:create_app --factory --reload` in `backend/`. A saved code change restarts the API.
- **Check command**, from `backend/` (Postgres must be running): `uv run ruff check . && uv run ruff format --check . && uv run python -m pyright && uv run python -m coverage run -m pytest && uv run python -m coverage report`

## History

v1 (2025) was my capstone, with code written with ChatGPT. v2 is a redesign where I make and document the decisions.

## Built with

Built with Claude Code as pair-programmer; architecture and decisions are documented in `docs/decisions` and are mine.

## Licence

Decided in [ADR-010](docs/decisions/010-repository-and-licence.md): MIT for the code ([`LICENSE`](LICENSE)), CC-BY-4.0 for the documents and drawings ([`docs/LICENSE`](docs/LICENSE)).
