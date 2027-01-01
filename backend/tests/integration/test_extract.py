"""From stored files to the current text of each source."""

from datetime import UTC, datetime, timedelta

import pytest

from app import queries
from app.sources.extract import extract_all
from app.sources.fetch import sync_sources
from app.sources.source_list import Source

BODY = "<p>Die Bewerbung ist über das Portal möglich und endet jedes Jahr im Sommer.</p>" * 5


def html(text, noise=""):
    return f"<html><!-- {noise} --><main><p>{text}</p>{BODY}</main></html>".encode()


class Setup:
    def __init__(self, conn, raw):
        self.conn, self.raw = conn, raw
        source = Source(
            "a-ki", "Uni A", "KI", "master", ["computer_engineering"], "https://uni.de/a", "faq"
        )
        self.source_id = sync_sources(conn, [source])[source.key]
        self.now = datetime(2027, 1, 1, tzinfo=UTC)

    def download(self, content, media_type="html"):
        import hashlib

        sha256 = hashlib.sha256(content).hexdigest()
        (self.raw / f"{sha256}.{media_type}").write_bytes(content)
        self.now += timedelta(days=1)
        queries.insert_snapshot(self.conn, self.source_id, sha256, media_type, "auto", self.now)

    def run(self):
        [result] = extract_all(self.conn, self.raw)
        return result

    def current_text(self):
        row = self.conn.execute(
            """SELECT v.content FROM sources JOIN source_versions v
               ON v.source_version_id = current_version_id"""
        ).fetchone()
        return row and row["content"]


@pytest.fixture
def setup(conn, tmp_path):
    return Setup(conn, tmp_path)


def test_first_text_is_stored_and_dated_like_its_file(setup):
    setup.download(html("Frist: 15. Juli"))
    assert setup.run().outcome == "new"
    assert "Frist: 15. Juli" in setup.current_text()
    row = setup.conn.execute("SELECT fetched_at, snapshot_id FROM source_versions").fetchone()
    assert row["fetched_at"] == setup.now
    assert row["snapshot_id"] is not None


def test_change_outside_the_text_is_no_change(setup):
    setup.download(html("Frist: 15. Juli", noise="generated in 24 ms"))
    setup.run()
    setup.download(html("Frist: 15. Juli", noise="generated in 26 ms"))
    assert setup.run().outcome == "unchanged"


def test_changed_text_shows_the_lines_that_differ(setup):
    setup.download(html("Frist: 15. Juli"))
    setup.run()
    setup.download(html("Frist: 31. Mai"))
    result = setup.run()
    assert result.outcome == "changed"
    assert result.diff == ["- Frist: 15. Juli", "+ Frist: 31. Mai"]


def test_page_that_returns_to_an_old_text_uses_it_again(setup):
    for text in ("Juli", "Mai", "Juli"):
        setup.download(html(text))
        setup.run()
    assert "Juli" in setup.current_text()


def test_almost_empty_page_is_a_failure_and_the_old_text_stays(setup):
    setup.download(html("Frist: 15. Juli"))
    setup.run()
    setup.download(b"<html><body>Please enable JavaScript</body></html>")
    assert setup.run().outcome == "failed"
    assert "15. Juli" in setup.current_text()


def test_unreadable_pdf_is_a_failure(setup):
    setup.download(b"%PDF-1.7 broken", "pdf")
    assert setup.run().outcome == "failed"


def test_source_without_a_file_is_skipped(setup):
    assert extract_all(setup.conn, setup.raw) == []
