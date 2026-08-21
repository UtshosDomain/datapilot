"""Block until the database accepts connections.

Used as the first step of the production start command: blueprint deploys
provision the web service and Postgres simultaneously, so the very first
boot can race database availability. Exits 0 as soon as SELECT 1 succeeds,
or 1 after the deadline so Render surfaces a loud failure.
"""
import os
import sys
import time

from sqlalchemy import create_engine, text

TIMEOUT_SECONDS = int(os.environ.get("DB_WAIT_TIMEOUT", "120"))
POLL_SECONDS = 3


def main() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        print("DATABASE_URL is not set", file=sys.stderr)
        sys.exit(1)

    # psycopg2 needs the psycopg2 driver default; normalize nothing — the URL
    # Render provides is already postgresql:// compatible with SQLAlchemy.
    deadline = time.time() + TIMEOUT_SECONDS
    attempt = 0
    while True:
        attempt += 1
        try:
            engine = create_engine(url, pool_pre_ping=True)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print(f"Database reachable after {attempt} attempt(s)")
            return
        except Exception as exc:  # noqa: BLE001 — any connect error means retry
            if time.time() >= deadline:
                print(
                    f"Database unreachable after {TIMEOUT_SECONDS}s: {exc}",
                    file=sys.stderr,
                )
                sys.exit(1)
            print(f"Attempt {attempt}: database not ready ({exc.__class__.__name__}); retrying...")
            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
