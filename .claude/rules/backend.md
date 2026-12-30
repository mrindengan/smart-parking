---
paths:
  - "backend/**"
---
# Backend rules (load only when working in backend/)

Shape and reasons: `docs/architecture.md` §4. In short:

- **`app/domain/` is pure.** No FastAPI, SQLAlchemy, MQTT or clock calls inside. Time comes in as an argument (`now`), so tests use a fake clock.
- **One door for bay changes.** Sensor message, check-in, timer, override and heartbeat loss all go through `domain/state_machine.py`. It returns the new state and the effects; it does not perform them.
- **Every route except `GET /healthz` declares a role** with `require_role()` from `app/auth/rbac.py`.
- **Errors are problem-details** (RFC 9457) with a stable `code` from `docs/interfaces.md`.
- **Migrations:** Alembic, one per change, never edit an applied one; Claude asks before touching `app/db/migrations/versions/`.
- **Contracts first:** a change to an endpoint or MQTT message changes `docs/interfaces.md` and `docs/openapi.yaml` in the same PR.
- **Writes go through `unit_of_work`** (`app/db/session.py`), the only place that commits. A test catches `.commit(`; `engine.begin()` and `session.begin()` also commit and are for review to catch.
- **Alembic** runs as `uv run python -m alembic …`; **helpers** live in `backend/tools/` and run as `uv run python -m tools.<name>`.
- **Check command**, from `backend/`: `uv run ruff check . && uv run ruff format --check . && uv run python -m pyright && uv run python -m coverage run -m pytest && uv run python -m coverage report`. Show its output before saying done.
- **Windows:** start pytest, pyright and uvicorn as `uv run python -m …`, never as their `.exe` launchers. Smart App Control blocks those (os error 4551).
