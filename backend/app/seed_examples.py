"""Loads the invented ÖRNEK programs from data/examples/.

    uv run python -m app.seed_examples

Programs that are already loaded are left alone, so your reviews are kept.
"""

import hashlib
from datetime import date
from pathlib import Path

import psycopg
import yaml
from psycopg import Connection
from psycopg.rows import dict_row

from app import queries
from app.requirements import record_requirement
from app.settings import ROOT, get_settings

EXAMPLES_DIR = ROOT / "data" / "examples"
EXAMPLES_WRITTEN_ON = date(2027, 1, 1)


def _seed_file(conn: Connection, path: Path) -> bool:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    program = data["program"] | {"is_example": True}
    if queries.get_program_degree(conn, program["program_id"]) is not None:
        return False
    queries.upsert_program(conn, program)
    content = data["source"]["content"]
    source_id = queries.upsert_source(
        conn, program | {"url": data["source"]["url"], "type": data["source"]["type"]}
    )
    version_id = queries.add_source_version(
        conn, source_id, hashlib.sha256(content.encode()).hexdigest(), content
    )
    for item in data["requirements"]:
        review_status = item.pop("review_status")
        requirement_id = record_requirement(
            conn,
            program_id=program["program_id"],
            source_version_id=version_id,
            checked_at=EXAMPLES_WRITTEN_ON,
            origin="example",
            **{"quote": None} | item,
        )
        queries.set_review_status(conn, requirement_id, review_status)
    return True


def seed_examples(conn: Connection) -> list[str]:
    with conn.transaction():
        return [
            path.stem for path in sorted(EXAMPLES_DIR.glob("*.yaml")) if _seed_file(conn, path)
        ]


if __name__ == "__main__":
    with psycopg.connect(get_settings().database_url, row_factory=dict_row) as connection:
        names = seed_examples(connection)
    print("\n".join(f"loaded {name}" for name in names) or "examples are already loaded")
