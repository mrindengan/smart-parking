FROM python:3.14-slim-trixie

# uv comes from its own image, pinned to the same version as the laptop and CI.
COPY --from=ghcr.io/astral-sh/uv:0.13.16 /uv /usr/local/bin/uv

# Use the Python of this image; never download another one.
ENV UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Packages first: this layer is rebuilt only when pyproject.toml or uv.lock change.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev

COPY app ./app

# The program runs as a normal user, not as root.
RUN useradd --system --no-create-home app
USER app

EXPOSE 8000

# The installed environment is used directly. `uv run` would try to install again at start.
CMD ["/app/.venv/bin/python", "-m", "uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
