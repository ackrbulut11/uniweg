"""Turns the newest file of each source into text and reports real changes.

    uv run python -m app.sources.extract
"""

import difflib
import hashlib
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row

from app import queries
from app.requirements import withdraw_outdated
from app.settings import get_settings
from app.sources.fetch import RAW_DIR
from app.sources.html_text import html_to_text
from app.sources.pdf_text import UnreadablePdf, pdf_to_text

MIN_CHARACTERS = 300  # less is a login page, a cookie wall or an error page
MAX_DIFF_LINES = 20

LABELS = {"new": "YENİ", "unchanged": "AYNI", "changed": "DEĞİŞTİ", "failed": "HATA"}


@dataclass(frozen=True)
class Result:
    name: str
    outcome: Literal["new", "unchanged", "changed", "failed"]
    note: str
    diff: list[str] = field(default_factory=list)


def _changed_lines(old: str, new: str) -> list[str]:
    lines = difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0)
    return [
        f"{line[0]} {line[1:].strip()}"
        for line in lines
        if line[0] in "+-" and line[1:].strip() and not line.startswith(("+++", "---"))
    ]


def _extract_one(conn: Connection, row: dict, raw_dir: Path) -> Result:
    name = f"{row['program_id'] or row['university']}, {row['type']}"
    content = (raw_dir / f"{row['sha256']}.{row['media_type']}").read_bytes()
    try:
        text = pdf_to_text(content) if row["media_type"] == "pdf" else html_to_text(content)
    except UnreadablePdf as error:
        return Result(name, "failed", str(error))
    if len(text) < MIN_CHARACTERS:
        return Result(name, "failed", f"Sayfada yalnızca {len(text)} karakter metin var")

    old = row["current_content"]
    if old == text:
        return Result(name, "unchanged", f"{len(text)} karakter")
    queries.add_source_version(
        conn,
        row["source_id"],
        hashlib.sha256(text.encode()).hexdigest(),
        text,
        snapshot_id=row["snapshot_id"],
        fetched_at=row["fetched_at"],
    )
    if old is None:
        return Result(name, "new", f"{len(text)} karakter")
    return Result(name, "changed", f"{len(text)} karakter", _changed_lines(old, text))


def extract_all(conn: Connection, raw_dir: Path = RAW_DIR) -> list[Result]:
    return [_extract_one(conn, row, raw_dir) for row in queries.list_newest_files(conn)]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    with psycopg.connect(
        get_settings().database_url, row_factory=dict_row, autocommit=True
    ) as conn:
        for result in extract_all(conn):
            print(f"{LABELS[result.outcome]:<8} {result.name:<48} {result.note}")
            for line in result.diff[:MAX_DIFF_LINES]:
                print(f"         {line[:160]}")
            if len(result.diff) > MAX_DIFF_LINES:
                print(f"         ... {len(result.diff) - MAX_DIFF_LINES} satır daha")
        for name in withdraw_outdated(conn):
            print(f"{name}: alıntı sayfada artık yok, onay kaldırıldı. Yeniden kontrol et.")


if __name__ == "__main__":
    main()
