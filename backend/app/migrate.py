"""Runs the numbered files in migrations/ in order, each exactly once.

    uv run python -m app.migrate
"""

import hashlib
import re
from pathlib import Path

import psycopg

from app.settings import get_settings

MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "migrations"
_NAME = re.compile(r"^\d{3}_\w+\.sql$")
_LOCK_ID = 7_301_127  # arbitrary; stops two runs from overlapping


class MigrationError(RuntimeError):
    pass


def _load(directory: Path) -> list[tuple[str, str, str]]:
    files = sorted(directory.glob("*.sql"))
    bad = [f.name for f in files if not _NAME.match(f.name)]
    if bad:
        raise MigrationError(f"migration names must look like 001_name.sql: {bad}")
    numbers = [f.name[:3] for f in files]
    if len(set(numbers)) != len(numbers):
        raise MigrationError("two migrations share a number")
    loaded = []
    for file in files:
        sql = file.read_text(encoding="utf-8")  # universal newlines: same hash on every OS
        loaded.append((file.name, sql, hashlib.sha256(sql.encode()).hexdigest()))
    return loaded


def migrate(database_url: str, directory: Path = MIGRATIONS_DIR) -> list[str]:
    """Applies pending migrations and returns their names."""
    migrations = _load(directory)
    applied_now = []
    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute("SELECT pg_advisory_lock(%s)", (_LOCK_ID,))
        conn.execute(
            """CREATE TABLE IF NOT EXISTS schema_migrations (
                   name text PRIMARY KEY,
                   sha256 text NOT NULL,
                   applied_at timestamptz NOT NULL DEFAULT now())"""
        )
        done = dict(conn.execute("SELECT name, sha256 FROM schema_migrations").fetchall())
        for name, sql, digest in migrations:
            if name in done:
                if done[name] != digest:
                    raise MigrationError(f"{name} changed after it was applied; add a new file")
                continue
            with conn.transaction():  # the file and its record succeed or fail together
                conn.execute(sql)
                conn.execute(
                    "INSERT INTO schema_migrations (name, sha256) VALUES (%s, %s)", (name, digest)
                )
            applied_now.append(name)
    return applied_now


if __name__ == "__main__":
    names = migrate(get_settings().database_url)
    print("\n".join(f"applied {name}" for name in names) or "nothing to apply")
