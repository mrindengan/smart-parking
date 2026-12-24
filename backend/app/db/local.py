"""The guard for scripts that may write to or drop a database: the seed and the test setup."""

import os

from sqlalchemy.engine import URL

# "postgres" is the name of the database service inside Docker Compose.
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1", "postgres"}
# The driver reads these from the machine and can then connect elsewhere than the address says.
REDIRECTING_VARIABLES = ("PGHOSTADDR", "PGSERVICE")


def require_local(url: URL) -> None:
    redirecting = [name for name in REDIRECTING_VARIABLES if name in os.environ]
    if redirecting:
        raise SystemExit(
            f"Refusing to touch the database: {', '.join(redirecting)} is set on this machine, "
            "which can point the connection somewhere else."
        )
    # A setting after "?" (host, hostaddr, service) can overrule the host, so none is accepted.
    if url.query:
        raise SystemExit(
            "Refusing to touch the database: the address has settings after '?' "
            f"({', '.join(url.query)}), which can point the connection somewhere else."
        )
    if url.host not in LOCAL_HOSTS:
        raise SystemExit(
            f"Refusing to touch the database on host '{url.host}': "
            "only a local database may be seeded or used by the tests."
        )
