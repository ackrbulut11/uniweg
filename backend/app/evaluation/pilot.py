"""The trial with 50 master programs: how well does adding programs in bulk work?

    uv run python -m app.evaluation.pilot fetch      download the pages and extract text
    uv run python -m app.evaluation.pilot run        read the requirements with the model
    uv run python -m app.evaluation.pilot report     count the results

Uses data/pilot/sources.csv and its own database, so the programs of the app, their
approvals and the other measurements stay as they are. Both commands continue where they
stopped.
"""

import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from threading import Lock
from time import monotonic

import psycopg
from langchain_core.callbacks import get_usage_metadata_callback
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

from app import queries
from app.catalog import load_catalog
from app.extraction.run import LABELS, extract_program
from app.migrate import migrate
from app.rag.llm import load_chat_model
from app.settings import ROOT, get_settings
from app.sources.downloader import Downloader, open_client
from app.sources.extract import _extract_one
from app.sources.fetch import RAW_DIR, fetch_all, sync_sources
from app.sources.source_list import load_sources

PILOT_DIR = ROOT / "data" / "pilot"
RESULTS = PILOT_DIR / "results.json"
DATABASE = "uniweg_pilot"
WORKERS = 16  # downloads; each has its own site
MODEL_WORKERS = 4


def _connect() -> psycopg.Connection:
    url = make_conninfo(get_settings().database_url, dbname=DATABASE)
    return psycopg.connect(url, row_factory=dict_row, autocommit=True)


def _create_database() -> None:
    with psycopg.connect(get_settings().database_url, autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DATABASE,)).fetchone():
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DATABASE)))
    migrate(make_conninfo(get_settings().database_url, dbname=DATABASE))


def fetch() -> None:
    _create_database()
    sources = load_sources(PILOT_DIR / "sources.csv")
    with _connect() as conn:
        ids = sync_sources(conn, sources)
        rows = conn.execute("SELECT source_id FROM sources WHERE last_result IN ('new', 'unchanged')")
        fetched = {row["source_id"] for row in rows}
    missing = [s for s in sources if ids[s.key] not in fetched]

    def fetch_university(university: str) -> None:
        # One worker per university: no site gets two requests at the same time.
        with _connect() as conn, open_client() as client:
            keys = tuple(s.key for s in missing if s.university == university)
            for result in fetch_all(conn, sources, Downloader(client), prefixes=keys):
                print(f"{result.outcome:<10} {result.source.key:<45} {result.note}", flush=True)

    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(fetch_university, dict.fromkeys(s.university for s in missing)))
    with _connect() as conn:
        files = [f for f in queries.list_newest_files(conn) if f["current_content"] is None]
    with ProcessPoolExecutor(6) as pool:  # reading PDFs is slow and uses only the processor
        for line in pool.map(_to_text, files):
            print(line, flush=True)


def _to_text(file: dict) -> str:
    name = f"{file['program_id'] or file['university']}-{file['type']}"
    try:
        with _connect() as conn:
            result = _extract_one(conn, file, RAW_DIR)
    except Exception as error:  # one broken file must not stop the others
        return f"text failed     {name:<45} {type(error).__name__}: {error}"
    return f"text {result.outcome:<10} {name:<45} {result.note}"


def run(limit: int | None = None) -> None:
    chat = load_chat_model(get_settings(), timeout=180)
    if chat.is_fake:
        sys.exit("LLM_API_KEY boş.")
    done = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    with _connect() as conn:
        rows = conn.execute(
            """SELECT DISTINCT program_id FROM sources
               WHERE active AND program_id IS NOT NULL AND current_version_id IS NOT NULL ORDER BY program_id"""
        ).fetchall()
    left = [
        row["program_id"]
        for row in rows
        if "error" in done.get(row["program_id"], {"error": "new"})
    ]
    lock = Lock()

    def read_program(program_id: str) -> None:
        start = monotonic()
        with _connect() as conn, get_usage_metadata_callback() as usage:
            try:
                results = extract_program(conn, program_id, chat.model)
                entry = {"fields": {r.field: [r.outcome, r.note] for r in results}}
            except Exception as error:  # one failed program must not stop the others
                entry = {"error": f"{type(error).__name__}: {str(error)[:300]}"}
        entry["seconds"] = round(monotonic() - start, 1)
        entry["tokens"] = {
            kind: sum(used[kind] for used in usage.usage_metadata.values())
            for kind in ("input_tokens", "output_tokens")
        }
        with lock:
            done[program_id] = entry
            RESULTS.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding="utf-8")
            print(program_id, entry.get("error", "tamam"), entry["seconds"], flush=True)

    with ThreadPoolExecutor(MODEL_WORKERS) as pool:
        list(pool.map(read_program, left[:limit]))


def report() -> None:
    done = json.loads(RESULTS.read_text(encoding="utf-8"))
    read = {k: v for k, v in done.items() if "error" not in v}
    print(f"Okunan program: {len(read)}/{len(done)}")
    for kind in ("input_tokens", "output_tokens"):
        print(f"{kind}: {sum(v['tokens'][kind] for v in done.values())}")
    outcomes = list(LABELS)
    print(f"{'':<22}" + "".join(f"{LABELS[o]:>12}" for o in outcomes))
    for spec in load_catalog().degrees["master"].fields:
        counts = Counter(v["fields"].get(spec.key, ["-"])[0] for v in read.values())
        print(f"{spec.key:<22}" + "".join(f"{counts[o]:>12}" for o in outcomes))
    for program_id, entry in done.items():
        if "error" in entry:
            print(f"HATA {program_id}: {entry['error']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    commands = {"fetch": fetch, "run": run, "report": report}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
