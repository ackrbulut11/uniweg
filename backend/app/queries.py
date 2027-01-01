"""Every SQL statement of the application. Values are always passed as parameters."""

from collections.abc import Sequence
from datetime import date, datetime

from psycopg import Connection
from psycopg.types.json import Jsonb

# --- Programs and sources


def upsert_program(conn: Connection, program: dict) -> None:
    conn.execute(
        """INSERT INTO programs
               (program_id, university, program, degree_level, departments, is_example)
           VALUES (%(program_id)s, %(university)s, %(program)s, %(degree_level)s,
                   %(departments)s, %(is_example)s)
           ON CONFLICT (program_id) DO UPDATE SET
               university = EXCLUDED.university,
               program = EXCLUDED.program,
               degree_level = EXCLUDED.degree_level,
               departments = EXCLUDED.departments,
               is_example = EXCLUDED.is_example""",
        program,
    )


def count_programs_by_degree(conn: Connection) -> dict[str, int]:
    rows = conn.execute(
        "SELECT degree_level, count(*) AS n FROM programs GROUP BY degree_level"
    ).fetchall()
    return {row["degree_level"]: row["n"] for row in rows}


def upsert_source(conn: Connection, source: dict) -> int:
    row = conn.execute(
        """INSERT INTO sources
               (program_id, university, degree_level, departments, url, type, is_example)
           VALUES (%(program_id)s, %(university)s, %(degree_level)s, %(departments)s,
                   %(url)s, %(type)s, %(is_example)s)
           ON CONFLICT (program_id, url) DO UPDATE SET
               university = EXCLUDED.university,
               degree_level = EXCLUDED.degree_level,
               departments = EXCLUDED.departments,
               type = EXCLUDED.type,
               is_example = EXCLUDED.is_example,
               active = true
           RETURNING source_id""",
        source,
    ).fetchone()
    return row["source_id"]


def retire_other_sources(conn: Connection, listed_ids: list[int]) -> None:
    """Sources that are not in the list any more stay stored but are not used."""
    conn.execute(
        "UPDATE sources SET active = false WHERE NOT is_example AND NOT source_id = ANY(%s)",
        (listed_ids,),
    )


def set_fetch_result(
    conn: Connection, source_id: int, result: str, note: str, at: datetime
) -> None:
    conn.execute(
        """UPDATE sources SET last_result = %s, last_note = %s, last_attempt_at = %s
           WHERE source_id = %s""",
        (result, note, at, source_id),
    )


def get_latest_snapshot(conn: Connection, source_id: int) -> dict | None:
    return conn.execute(
        """SELECT snapshot_id, sha256, fetched_at FROM snapshots
           WHERE source_id = %s ORDER BY snapshot_id DESC LIMIT 1""",
        (source_id,),
    ).fetchone()


def insert_snapshot(
    conn: Connection, source_id: int, sha256: str, media_type: str, origin: str, seen_at: datetime
) -> None:
    conn.execute(
        """INSERT INTO snapshots (source_id, sha256, media_type, origin, fetched_at, seen_at)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (source_id, sha256, media_type, origin, seen_at, seen_at),
    )


def touch_snapshot(conn: Connection, snapshot_id: int, seen_at: datetime) -> None:
    conn.execute(
        "UPDATE snapshots SET seen_at = greatest(seen_at, %s) WHERE snapshot_id = %s",
        (seen_at, snapshot_id),
    )


def list_newest_files(conn: Connection) -> list[dict]:
    """Newest downloaded file of each source in use, with the text used so far."""
    return conn.execute(
        """SELECT DISTINCT ON (s.source_id)
                  s.source_id, s.program_id, s.university, s.type,
                  n.snapshot_id, n.sha256, n.media_type, n.fetched_at,
                  v.content AS current_content
           FROM sources s
           JOIN snapshots n USING (source_id)
           LEFT JOIN source_versions v ON v.source_version_id = s.current_version_id
           WHERE s.active
           ORDER BY s.source_id, n.snapshot_id DESC"""
    ).fetchall()


def add_source_version(
    conn: Connection,
    source_id: int,
    sha256: str,
    content: str,
    snapshot_id: int | None = None,
    fetched_at: datetime | None = None,
) -> int:
    """Makes this text the current one. A text that was stored before is used again."""
    row = conn.execute(
        """WITH version AS (
               INSERT INTO source_versions (source_id, sha256, content, snapshot_id, fetched_at)
               VALUES (%s, %s, %s, %s, coalesce(%s, now()))
               ON CONFLICT (source_id, sha256) DO UPDATE SET sha256 = EXCLUDED.sha256
               RETURNING source_id, source_version_id)
           UPDATE sources s SET current_version_id = version.source_version_id
           FROM version WHERE s.source_id = version.source_id
           RETURNING s.current_version_id""",
        (source_id, sha256, content, snapshot_id, fetched_at),
    ).fetchone()
    return row["current_version_id"]


def get_source_content(conn: Connection, source_version_id: int) -> str | None:
    row = conn.execute(
        "SELECT content FROM source_versions WHERE source_version_id = %s", (source_version_id,)
    ).fetchone()
    return row and row["content"]


# --- Requirements


def get_program_degree(conn: Connection, program_id: str) -> str | None:
    row = conn.execute(
        "SELECT degree_level FROM programs WHERE program_id = %s", (program_id,)
    ).fetchone()
    return row and row["degree_level"]


def supersede_requirement(conn: Connection, program_id: str, field: str) -> None:
    conn.execute(
        """UPDATE requirements SET superseded_at = now()
           WHERE program_id = %s AND field = %s AND superseded_at IS NULL""",
        (program_id, field),
    )


def insert_requirement(
    conn: Connection,
    *,
    program_id: str,
    field: str,
    value: dict | None,
    quote: str | None,
    source_version_id: int | None,
    checked_at: date,
    ambiguous: bool,
    note: str | None,
    alternative_group: str | None,
    origin: str,
    history_only: bool,
) -> int:
    row = conn.execute(
        """INSERT INTO requirements
               (program_id, field, value, quote, source_version_id, checked_at,
                ambiguous, note, alternative_group, origin, superseded_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CASE WHEN %s THEN now() END)
           RETURNING requirement_id""",
        (
            program_id,
            field,
            None if value is None else Jsonb(value),
            quote,
            source_version_id,
            checked_at,
            ambiguous,
            note,
            alternative_group,
            origin,
            history_only,
        ),
    ).fetchone()
    return row["requirement_id"]


def get_current_requirement(conn: Connection, program_id: str, field: str) -> dict | None:
    """With the text its source has now, which may differ from the one it was read from."""
    return conn.execute(
        """SELECT r.requirement_id, r.value, r.quote, r.ambiguous, r.review_status,
                  r.alternative_group, coalesce(now_used.content, '') AS current_content
           FROM requirements r
           LEFT JOIN source_versions v USING (source_version_id)
           LEFT JOIN sources s ON s.source_id = v.source_id AND s.active
           LEFT JOIN source_versions now_used
               ON now_used.source_version_id = s.current_version_id
           WHERE r.program_id = %s AND r.field = %s AND r.superseded_at IS NULL""",
        (program_id, field),
    ).fetchone()


# When a page was last seen unchanged, in German time.
_CHECKED_AT = """(coalesce((SELECT max(n.seen_at) FROM snapshots n
                             WHERE n.source_id = s.source_id), v.fetched_at)
                   AT TIME ZONE 'Europe/Berlin')::date"""


def refresh_current_requirement(conn: Connection, program_id: str, field: str) -> None:
    """Moves a value that still stands to the current text and check date of its source."""
    conn.execute(
        f"""UPDATE requirements r
            SET source_version_id = v.source_version_id, checked_at = {_CHECKED_AT}
            FROM source_versions old
            JOIN sources s USING (source_id)
            JOIN source_versions v ON v.source_version_id = s.current_version_id
            WHERE old.source_version_id = r.source_version_id
              AND r.program_id = %s AND r.field = %s AND r.superseded_at IS NULL""",
        (program_id, field),
    )


def list_program_texts(conn: Connection, program_id: str) -> list[dict]:
    """Current texts of a program and the university-wide pages of its university."""
    return conn.execute(
        f"""SELECT v.source_version_id, v.content, s.program_id, s.type, s.url,
                   {_CHECKED_AT} AS checked_at
            FROM programs p
            JOIN sources s ON s.program_id = p.program_id
                OR (s.program_id IS NULL AND s.university = p.university
                    AND s.degree_level IN (p.degree_level, 'all'))
            JOIN source_versions v ON v.source_version_id = s.current_version_id
            WHERE p.program_id = %s AND s.active
            ORDER BY s.program_id NULLS LAST, s.source_id""",
        (program_id,),
    ).fetchall()


def list_extracted(conn: Connection) -> list[dict]:
    """The newest answer of the model for each field, whatever a person decided later."""
    return conn.execute(
        """SELECT DISTINCT ON (r.program_id, r.field)
                  r.program_id, r.field, r.value, r.quote, r.ambiguous, r.note,
                  r.alternative_group, v.content
           FROM requirements r
           LEFT JOIN source_versions v USING (source_version_id)
           WHERE r.origin = 'llm'
           ORDER BY r.program_id, r.field, r.requirement_id DESC"""
    ).fetchall()


def set_review_status(conn: Connection, requirement_id: int, status: str) -> bool:
    """False if the row does not exist or was replaced by a newer extraction."""
    cursor = conn.execute(
        """UPDATE requirements
           SET review_status = %s,
               reviewed_at = CASE WHEN %s = 'pending' THEN NULL ELSE now() END
           WHERE requirement_id = %s AND superseded_at IS NULL""",
        (status, status, requirement_id),
    )
    return cursor.rowcount == 1


def list_programs(conn: Connection, degree_level: str | None = None) -> list[dict]:
    return conn.execute(
        """SELECT program_id, university, program, degree_level, departments, is_example
           FROM programs
           WHERE %(degree)s::text IS NULL OR degree_level = %(degree)s
           ORDER BY university, program""",
        {"degree": degree_level},
    ).fetchall()


def list_current_requirements(conn: Connection, degree_level: str | None = None) -> list[dict]:
    return conn.execute(
        """SELECT r.requirement_id, r.program_id, r.field, r.value, r.quote, r.checked_at,
                  r.ambiguous, r.note, r.alternative_group, r.review_status,
                  s.url
           FROM requirements r
           JOIN programs p USING (program_id)
           LEFT JOIN source_versions v USING (source_version_id)
           LEFT JOIN sources s USING (source_id)
           WHERE r.superseded_at IS NULL
             AND (%(degree)s::text IS NULL OR p.degree_level = %(degree)s)
           ORDER BY r.program_id, r.requirement_id""",
        {"degree": degree_level},
    ).fetchall()


# --- Chunks


def _vector(values: Sequence[float]) -> str:
    return "[" + ",".join(map(repr, map(float, values))) + "]"


def list_unindexed_versions(conn: Connection) -> list[dict]:
    """Current text of each source in use, if it has no chunks yet."""
    return conn.execute(
        """SELECT v.source_version_id, v.content
           FROM sources s
           JOIN source_versions v ON v.source_version_id = s.current_version_id
           WHERE s.active AND NOT EXISTS (
               SELECT 1 FROM chunks c WHERE c.source_version_id = v.source_version_id)
           ORDER BY v.source_version_id"""
    ).fetchall()


def insert_chunks(
    conn: Connection,
    source_version_id: int,
    texts: Sequence[str],
    embeddings: Sequence[Sequence[float]],
) -> None:
    rows = [
        (source_version_id, ordinal, text, _vector(embedding))
        for ordinal, (text, embedding) in enumerate(zip(texts, embeddings, strict=True))
    ]
    with conn.cursor() as cursor:
        cursor.executemany(
            """INSERT INTO chunks (source_version_id, ordinal, content, embedding)
               VALUES (%s, %s, %s, %s::vector)""",
            rows,
        )


def search_chunks_by_vector(conn: Connection, embedding: Sequence[float], limit: int) -> list[dict]:
    """Nearest chunks by cosine distance, current text of each source only."""
    return conn.execute(
        """SELECT c.chunk_id, c.content, s.url, s.university, p.program, s.is_example,
                  v.fetched_at, 1 - (c.embedding <=> %(query)s::vector) AS similarity
           FROM sources s
           JOIN source_versions v ON v.source_version_id = s.current_version_id
           JOIN chunks c ON c.source_version_id = v.source_version_id
           LEFT JOIN programs p USING (program_id)
           WHERE s.active
           ORDER BY c.embedding <=> %(query)s::vector
           LIMIT %(limit)s""",
        {"query": _vector(embedding), "limit": limit},
    ).fetchall()
