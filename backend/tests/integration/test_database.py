from datetime import date

import psycopg
import pytest

from app import queries
from app.migrate import MigrationError, migrate
from app.rag.index import index_sources
from app.requirements import RejectedValue, load_programs, record_requirement
from app.seed_examples import seed_examples

PROGRAM = "ornek-a-ki"


def record(conn, **overrides):
    version = conn.execute("SELECT min(source_version_id) AS id FROM source_versions").fetchone()
    data = {
        "program_id": PROGRAM,
        "field": "total_ects",
        "value": {"min_ects": 180},
        "quote": "mit mindestens 180 ECTS-Punkten",
        "source_version_id": version["id"],
        "checked_at": date(2027, 1, 2),
        "origin": "manual",
    }
    return record_requirement(conn, **(data | overrides))


def current(conn, field="total_ects"):
    program = next(p for p in load_programs(conn, "master") if p.program_id == PROGRAM)
    return next(r for r in program.requirements if r.field == field)


# --- Migrations


def test_migrations_run_once_and_in_order(empty_database, tmp_path):
    (tmp_path / "002_b.sql").write_text("INSERT INTO t VALUES (1)")
    (tmp_path / "001_a.sql").write_text("CREATE TABLE t (x int)")
    url = empty_database.database_url
    assert migrate(url, tmp_path) == ["001_a.sql", "002_b.sql"]
    assert migrate(url, tmp_path) == []


def test_failed_migration_leaves_nothing_behind(empty_database, tmp_path):
    (tmp_path / "001_a.sql").write_text("CREATE TABLE t (x int); SELECT nonsense")
    url = empty_database.database_url
    with pytest.raises(psycopg.Error):
        migrate(url, tmp_path)
    with psycopg.connect(url) as conn:
        assert conn.execute("SELECT to_regclass('t')").fetchone() == (None,)


def test_changing_an_applied_migration_is_an_error(empty_database, tmp_path):
    file = tmp_path / "001_a.sql"
    file.write_text("CREATE TABLE t (x int)")
    migrate(empty_database.database_url, tmp_path)
    file.write_text("CREATE TABLE t (x text)")
    with pytest.raises(MigrationError):
        migrate(empty_database.database_url, tmp_path)


# --- Recording values


def test_new_value_starts_pending_even_if_the_old_one_was_approved(conn):
    seed_examples(conn)
    assert current(conn).review_status == "approved"
    record(conn)
    assert current(conn).review_status == "pending"


@pytest.mark.parametrize(
    "overrides",
    [
        {"quote": "mindestens 210 ECTS-Punkten"},
        {"quote": None},
        {"source_version_id": None},
        {"source_version_id": 999_999},
        {"value": {"min_ects": "viele"}},
        {"value": {"wrong_key": 1}},
        {"field": "no_such_field"},
        {"program_id": "no-such-program"},
    ],
)
def test_invalid_value_is_rejected_and_the_old_one_stays(conn, overrides):
    seed_examples(conn)
    with pytest.raises(RejectedValue):
        record(conn, **overrides)
    assert current(conn).review_status == "approved"


def test_sql_in_a_value_is_stored_as_plain_text(conn):
    seed_examples(conn)
    note = "'); DROP TABLE requirements; --"
    record(conn, note=note)
    assert current(conn).note == note


def test_field_without_data_is_reported_as_absent(conn):
    seed_examples(conn)
    queries.supersede_requirement(conn, PROGRAM, "total_ects")
    assert current(conn).review_status == "absent"


def test_seeding_twice_keeps_reviews(conn):
    assert len(seed_examples(conn)) == 2
    record(conn)
    assert seed_examples(conn) == []
    assert current(conn).review_status == "pending"


# --- Chunks


def test_only_the_newest_version_of_a_source_is_searched(conn, embeddings):
    seed_examples(conn)
    whole = lambda text: [text]  # noqa: E731
    index_sources(conn, embeddings, whole)
    source = conn.execute("SELECT min(source_id) AS id FROM sources").fetchone()["id"]
    queries.add_source_version(conn, source, "new-hash", "Neue Fassung")
    assert index_sources(conn, embeddings, whole) == 1

    found = queries.search_chunks_by_vector(conn, embeddings.embed_query("Neue Fassung"), 10)
    assert len(found) == 2
    assert found[0]["content"] == "Neue Fassung"
    assert found[0]["similarity"] == pytest.approx(1)
