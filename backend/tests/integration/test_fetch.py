"""Storing downloads: versions, changes and hand-saved files."""

import hashlib
import os
from datetime import UTC, datetime, timedelta

import pytest

from app import queries
from app.sources.downloader import Blocked, Failed, Page
from app.sources.fetch import fetch_all
from app.sources.source_list import Source

URL = "https://uni.de/a"
START = datetime(2027, 1, 1, tzinfo=UTC)


def source(**overrides):
    data = {
        "program_id": "a-ki",
        "university": "Uni A",
        "program": "KI",
        "degree_level": "master",
        "departments": ["computer_engineering"],
        "url": URL,
        "type": "regulations",
    }
    return Source(**(data | overrides))


class Setup:
    def __init__(self, conn, tmp_path):
        self.conn, self.raw, self.manual = conn, tmp_path / "raw", tmp_path / "manual"
        self.manual.mkdir()
        self.answers = {}
        self.now = START

    def get(self, url):  # stands in for the downloader
        answer = self.answers[url]
        if isinstance(answer, Exception):
            raise answer
        return Page(answer, "html")

    def run(self, answer=None, sources=None, days=1):
        if answer is not None:
            self.answers[URL] = answer
        self.now += timedelta(days=days)
        return fetch_all(
            self.conn, sources or [source()], self, self.raw, self.manual, now=lambda: self.now
        )

    def outcome(self, answer=None):
        [result] = self.run(answer)
        return result.outcome

    def snapshots(self):
        return self.conn.execute("SELECT * FROM snapshots ORDER BY snapshot_id").fetchall()

    def save_by_hand(self, name, content, saved_at):
        path = self.manual / name
        path.write_bytes(content)
        os.utime(path, (saved_at.timestamp(), saved_at.timestamp()))


@pytest.fixture
def setup(conn, tmp_path):
    return Setup(conn, tmp_path)


def test_first_download_stores_bytes_hash_and_date(setup):
    assert setup.outcome(b"<html>1") == "new"
    [row] = setup.snapshots()
    assert row["sha256"] == hashlib.sha256(b"<html>1").hexdigest()
    assert row["fetched_at"] == START + timedelta(days=1)
    assert (setup.raw / f"{row['sha256']}.html").read_bytes() == b"<html>1"


def test_unchanged_page_only_updates_the_date_last_seen(setup):
    setup.run(b"<html>1")
    assert setup.outcome(b"<html>1") == "unchanged"
    [row] = setup.snapshots()
    assert row["seen_at"] - row["fetched_at"] == timedelta(days=1)


def test_change_is_reported_and_the_old_version_stays(setup):
    setup.run(b"<html>1")
    assert setup.outcome(b"<html>2") == "changed"
    assert [(setup.raw / f"{s['sha256']}.html").read_bytes() for s in setup.snapshots()] == [
        b"<html>1",
        b"<html>2",
    ]


def test_page_that_returns_to_an_old_text_counts_as_changed(setup):
    for body in (b"<html>1", b"<html>2"):
        setup.run(body)
    assert setup.outcome(b"<html>1") == "changed"
    assert len(setup.snapshots()) == 3


def test_blocked_page_without_a_saved_file_asks_for_one(setup):
    [result] = setup.run(Blocked("robots.txt"))
    assert result.outcome == "manual"
    assert "a-ki-regulations" in result.note
    assert setup.snapshots() == []


def test_blocked_page_uses_the_saved_file_and_its_own_date(setup):
    saved = START - timedelta(days=20)
    setup.save_by_hand("a-ki-regulations.pdf", b"%PDF-1.7", saved)
    assert setup.outcome(Blocked("robots.txt")) == "new"
    [row] = setup.snapshots()
    assert (row["origin"], row["media_type"], row["fetched_at"]) == ("manual", "pdf", saved)
    # The university's page was not looked at today, so the date must not move.
    assert setup.outcome() == "unchanged"
    assert setup.snapshots()[0]["seen_at"] == saved


def test_saved_file_is_not_used_when_the_download_is_allowed(setup):
    setup.save_by_hand("a-ki-regulations.html", b"<html>old", START)
    setup.run(b"<html>live")
    assert [s["origin"] for s in setup.snapshots()] == ["auto"]


def test_unusable_saved_files_are_failures(setup):
    setup.save_by_hand("a-ki-regulations.pdf", b"<html>not a pdf", START)
    assert setup.outcome(Blocked("x")) == "failed"
    setup.save_by_hand("a-ki-regulations.pdf", b"%PDF-1", START)
    setup.save_by_hand("a-ki-regulations.html", b"<html>", START)
    assert setup.outcome() == "failed"


def test_failure_keeps_the_last_version_and_does_not_stop_the_others(setup):
    setup.run(b"<html>1")
    other = source(type="faq", url="https://uni.de/b")
    setup.answers |= {URL: Failed("HTTP 500"), other.url: b"<html>b"}
    results = setup.run(sources=[source(), other])
    assert [r.outcome for r in results] == ["failed", "new"]
    assert len(setup.snapshots()) == 2
    row = setup.conn.execute("SELECT * FROM sources WHERE url = %s", (URL,)).fetchone()
    assert (row["last_result"], row["last_note"]) == ("failed", "HTTP 500")


def test_listed_program_appears_without_any_requirement(setup):
    setup.run(b"<html>1")
    [program] = queries.list_programs(setup.conn, "master")
    assert program["is_example"] is False
    assert queries.list_current_requirements(setup.conn) == []


def test_source_removed_from_the_list_is_retired_but_kept(setup, embeddings):
    from app.rag.chunking import Chunk
    from app.rag.index import index_sources

    setup.run(b"<html>1")
    row = setup.conn.execute("SELECT source_id FROM sources").fetchone()
    queries.add_source_version(setup.conn, row["source_id"], "h", "Alte Ordnung")
    index_sources(setup.conn, embeddings, lambda text: [Chunk("", text, None)])
    query = embeddings.embed_query("Ordnung")
    assert len(queries.search_chunks(setup.conn, embedding=query, limit=5)) == 1

    newer = source(url="https://uni.de/new")
    setup.answers[newer.url] = b"<html>new"
    setup.run(sources=[newer])
    assert queries.search_chunks(setup.conn, embedding=query, limit=5) == []
    assert len(setup.snapshots()) == 2


def test_fetching_a_part_of_the_list_leaves_the_rest_alone(setup):
    other = source(type="faq", url="https://uni.de/b")
    setup.answers = {URL: b"<html>a", other.url: b"<html>b"}
    args = (setup.conn, [source(), other], setup, setup.raw, setup.manual)
    results = fetch_all(*args, prefixes=("a-ki-faq",))
    assert [r.source.key for r in results] == ["a-ki-faq"]
    rows = setup.conn.execute("SELECT active FROM sources").fetchall()
    assert [r["active"] for r in rows] == [True, True]


def test_example_sources_are_not_retired(setup):
    from app.seed_examples import seed_examples

    seed_examples(setup.conn)
    setup.run(b"<html>1")
    rows = setup.conn.execute("SELECT active FROM sources WHERE is_example").fetchall()
    assert rows and all(r["active"] for r in rows)
