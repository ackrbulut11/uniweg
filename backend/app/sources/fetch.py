"""Downloads the pages in data/sources.csv and reports what changed.

    uv run python -m app.sources.fetch
    uv run python -m app.sources.fetch wuerzburg fau-ai     (only keys starting with these)
"""

import hashlib
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, Protocol

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row

from app import queries
from app.settings import ROOT, get_settings
from app.sources.downloader import Blocked, Downloader, Failed, Page, media_type_of, open_client
from app.sources.source_list import Source, load_sources

RAW_DIR = ROOT / "data" / "raw"
MANUAL_DIR = ROOT / "data" / "manual"

Outcome = Literal["new", "unchanged", "changed", "manual", "failed"]
LABELS: dict[Outcome, str] = {
    "new": "YENİ",
    "unchanged": "DEĞİŞMEDİ",
    "changed": "DEĞİŞTİ",
    "manual": "ELLE KAYDET",
    "failed": "HATA",
}


class PageGetter(Protocol):
    def get(self, url: str) -> Page: ...


@dataclass(frozen=True)
class Result:
    source: Source
    outcome: Outcome
    note: str


def _read_manual_file(source: Source, manual_dir: Path) -> tuple[Page, datetime] | None:
    """The hand-saved file and the time it was saved."""
    files = [
        path
        for suffix in (".html", ".htm", ".pdf")
        if (path := manual_dir / f"{source.key}{suffix}").is_file()
    ]
    if not files:
        return None
    if len(files) > 1:
        raise Failed(f"Birden fazla elle kaydedilmiş dosya var: {', '.join(f.name for f in files)}")
    [path] = files
    content = path.read_bytes()
    media_type = media_type_of(content)
    if (media_type == "pdf") != (path.suffix == ".pdf"):
        raise Failed(f"{path.name} dosyasının içeriği uzantısıyla uyuşmuyor")
    return Page(content, media_type), datetime.fromtimestamp(path.stat().st_mtime, UTC)


def _store(
    conn: Connection, source_id: int, page: Page, origin: str, seen_at: datetime, raw_dir: Path
) -> tuple[Outcome, str]:
    sha256 = hashlib.sha256(page.content).hexdigest()
    latest = queries.get_latest_snapshot(conn, source_id)
    if latest and latest["sha256"] == sha256:
        queries.touch_snapshot(conn, latest["snapshot_id"], seen_at)
        return "unchanged", f"{latest['fetched_at']:%Y-%m-%d} tarihinden beri aynı"

    path = raw_dir / f"{sha256}.{page.media_type}"
    if not path.exists():
        raw_dir.mkdir(parents=True, exist_ok=True)
        # Written under another name first, so a crash cannot leave half a file.
        partial = path.with_suffix(".part")
        partial.write_bytes(page.content)
        partial.replace(path)
    queries.insert_snapshot(conn, source_id, sha256, page.media_type, origin, seen_at)
    size = f"{page.media_type.upper()}, {len(page.content) / 1024:.0f} KB, {sha256[:12]}"
    if latest:
        return "changed", f"{size}; önceki {latest['fetched_at']:%Y-%m-%d}, {latest['sha256'][:12]}"
    return "new", size


def _fetch_one(
    conn: Connection,
    source: Source,
    source_id: int,
    getter: PageGetter,
    raw_dir: Path,
    manual_dir: Path,
    now: Callable[[], datetime],
) -> Result:
    try:
        try:
            page = getter.get(source.url)
            outcome, note = _store(conn, source_id, page, "auto", now(), raw_dir)
        except Blocked as blocked:
            saved = _read_manual_file(source, manual_dir)
            if saved is None:
                outcome = "manual"
                note = f"{blocked}. data/manual/{source.key}.html veya .pdf olarak kaydet"
            else:
                page, saved_at = saved
                outcome, note = _store(conn, source_id, page, "manual", saved_at, raw_dir)
                note = f"{note} (elle kaydedilen dosya, {saved_at:%Y-%m-%d})"
    except Failed as failure:
        outcome, note = "failed", str(failure)
    queries.set_fetch_result(conn, source_id, outcome, note, now())
    return Result(source, outcome, note)


def sync_sources(conn: Connection, sources: list[Source]) -> dict[str, int]:
    """Makes programs and sources match the list. Returns source ids by key."""
    ids = {}
    with conn.transaction():
        for source in sources:
            program_id = None if source.is_university_wide else source.program_id
            data = vars(source) | {"program_id": program_id, "is_example": False}
            if program_id:
                queries.upsert_program(conn, data)
            ids[source.key] = queries.upsert_source(conn, data)
        queries.retire_other_sources(conn, list(ids.values()))
    return ids


def fetch_all(
    conn: Connection,
    sources: list[Source],
    getter: PageGetter,
    raw_dir: Path = RAW_DIR,
    manual_dir: Path = MANUAL_DIR,
    *,
    prefixes: tuple[str, ...] = (),
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    report: Callable[[Result], None] = lambda result: None,
) -> list[Result]:
    """Fetches the sources whose key starts with a prefix, or all without prefixes."""
    ids = sync_sources(conn, sources)
    results = []
    for source in sources:
        if prefixes and not source.key.startswith(prefixes):
            continue
        result = _fetch_one(conn, source, ids[source.key], getter, raw_dir, manual_dir, now)
        report(result)
        results.append(result)
    return results


def _print(result: Result) -> None:
    print(f"{LABELS[result.outcome]:<12} {result.source.key:<38} {result.note}", flush=True)


def main(prefixes: list[str]) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    MANUAL_DIR.mkdir(parents=True, exist_ok=True)
    with (
        open_client() as client,
        # autocommit: a page that is stored stays stored if a later one crashes.
        psycopg.connect(
            get_settings().database_url, row_factory=dict_row, autocommit=True
        ) as conn,
    ):
        results = fetch_all(
            conn, load_sources(), Downloader(client), prefixes=tuple(prefixes), report=_print
        )
    counts = {label: sum(r.outcome == key for r in results) for key, label in LABELS.items()}
    print("\n" + ", ".join(f"{label}: {n}" for label, n in counts.items() if n))


if __name__ == "__main__":
    main(sys.argv[1:])
