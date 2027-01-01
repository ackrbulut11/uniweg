"""Every SQL statement of the application. Values are always passed as parameters."""

import re
from collections.abc import Sequence
from datetime import date, datetime
from typing import TYPE_CHECKING

from psycopg import Connection
from psycopg.types.json import Jsonb

if TYPE_CHECKING:
    from app.rag.chunking import Chunk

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


# Invented programs must not stand between real ones a person may apply to.
_SHOWN_PROGRAMS = """(NOT p.is_example OR NOT EXISTS (
          SELECT 1 FROM programs r
          WHERE NOT r.is_example AND r.degree_level = p.degree_level))"""


def count_programs_by_degree(conn: Connection) -> dict[str, int]:
    rows = conn.execute(
        f"""SELECT degree_level, count(*) AS n FROM programs p
            WHERE {_SHOWN_PROGRAMS} GROUP BY degree_level"""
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


def set_note(conn: Connection, requirement_id: int, note: str) -> None:
    conn.execute(
        "UPDATE requirements SET note = %s WHERE requirement_id = %s", (note, requirement_id)
    )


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


def list_shown_programs(conn: Connection, degree_level: str) -> list[dict]:
    return conn.execute(
        f"""SELECT program_id, university, program, degree_level, departments, is_example
            FROM programs p
            WHERE degree_level = %s AND {_SHOWN_PROGRAMS}
            ORDER BY university, program""",
        (degree_level,),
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


def list_current_texts(conn: Connection) -> list[dict]:
    return conn.execute(
        """SELECT s.url, v.content
           FROM sources s
           JOIN source_versions v ON v.source_version_id = s.current_version_id
           WHERE s.active AND NOT s.is_example"""
    ).fetchall()


# --- Chunks


def _vector(values: Sequence[float]) -> str:
    return "[" + ",".join(map(repr, map(float, values))) + "]"


def list_unindexed_versions(conn: Connection) -> list[dict]:
    """Current text of each source in use, if it has no chunks yet."""
    return conn.execute(
        """SELECT v.source_version_id, v.content, s.university, p.program,
                  ARRAY(SELECT o.program FROM programs o WHERE o.university = s.university
                        ORDER BY o.program) AS university_programs
           FROM sources s
           JOIN source_versions v ON v.source_version_id = s.current_version_id
           LEFT JOIN programs p USING (program_id)
           WHERE s.active AND NOT EXISTS (
               SELECT 1 FROM chunks c WHERE c.source_version_id = v.source_version_id)
           ORDER BY v.source_version_id"""
    ).fetchall()


def insert_chunks(
    conn: Connection,
    source_version_id: int,
    chunks: "Sequence[Chunk]",
    embeddings: Sequence[Sequence[float]],
) -> None:
    rows = [
        (source_version_id, ordinal, chunk.heading, chunk.content, chunk.page, _vector(embedding))
        for ordinal, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True))
    ]
    with conn.cursor() as cursor:
        cursor.executemany(
            """INSERT INTO chunks (source_version_id, ordinal, heading, content, page, embedding)
               VALUES (%s, %s, %s, %s, %s, %s::vector)""",
            rows,
        )


def delete_all_chunks(conn: Connection) -> None:
    conn.execute("TRUNCATE chunks")


# The invented examples are only for trying the app without real pages.
_EXAMPLES_ONLY_WITHOUT_REAL_PAGES = """NOT EXISTS (
          SELECT 1 FROM sources r JOIN chunks rc ON rc.source_version_id = r.current_version_id
          WHERE r.active AND NOT r.is_example)"""


def list_shown_requirements(
    conn: Connection, university: str | None = None, without_programs: Sequence[str] = ()
) -> list[dict]:
    """Current requirements of the programs whose pages search_chunks looks at."""
    return conn.execute(
        f"""SELECT p.program_id, p.university, p.program, p.degree_level, p.is_example,
                   r.field, r.value, r.quote, r.ambiguous, r.review_status,
                   r.alternative_group, r.checked_at, s.url
            FROM requirements r
            JOIN programs p USING (program_id)
            LEFT JOIN source_versions v USING (source_version_id)
            LEFT JOIN sources s USING (source_id)
            WHERE r.superseded_at IS NULL
              AND p.is_example = {_EXAMPLES_ONLY_WITHOUT_REAL_PAGES}
              AND (%(university)s::text IS NULL OR p.university = %(university)s)
              AND NOT p.program_id = ANY(%(without_programs)s::text[])
            ORDER BY p.university, p.program, r.requirement_id""",
        {"university": university, "without_programs": list(without_programs)},
    ).fetchall()


# Two rankings that cannot be compared by their scores (cosine distance and ts_rank)
# are merged by position: 1 / (60 + rank), added up. This is reciprocal rank fusion.
# The position by words counts twice, because it is the more reliable of the two when the
# question is Turkish and the page is German.
_HYBRID_SEARCH = f"""
WITH searched AS (
    -- Only ids. With the other columns PostgreSQL would copy them into a temporary
    -- result and could no longer use the index on words.
    SELECT c.chunk_id
    FROM sources s
    JOIN chunks c ON c.source_version_id = s.current_version_id
    WHERE s.active
      AND s.is_example = {_EXAMPLES_ONLY_WITHOUT_REAL_PAGES}
      AND (%(university)s::text IS NULL OR s.university = %(university)s)
      AND NOT coalesce(s.program_id = ANY(%(without_programs)s::text[]), false)
), by_meaning AS (
    SELECT chunk_id, row_number() OVER (ORDER BY distance, chunk_id) AS rank
    FROM (SELECT chunk_id, embedding <=> %(embedding)s::vector AS distance
          FROM searched JOIN chunks USING (chunk_id) ORDER BY distance LIMIT %(candidates)s) nearest
), matches AS (
    SELECT chunk_id, query, ts_rank_cd(words, query, 32) AS strength  -- 32: between 0 and 1
    FROM chunks
    JOIN searched USING (chunk_id)
    JOIN (SELECT to_tsquery('german', text) || to_tsquery('english', text) AS query
          FROM unnest(%(concepts)s::text[]) AS text
          UNION
          SELECT phraseto_tsquery('simple', text)
          FROM unnest(%(own_words)s::text[]) AS text) concepts ON words @@ query
), rarity AS (
    -- A concept found in every chunk says nothing (weight 0), a rare one says a lot.
    SELECT query, ln((SELECT count(*) FROM searched)::float / count(*)) AS weight
    FROM matches GROUP BY query
), by_words AS (
    SELECT chunk_id, score, row_number() OVER (ORDER BY score DESC, chunk_id) AS rank
    FROM (SELECT chunk_id, sum(weight * (1 + strength)) AS score
          FROM matches JOIN rarity USING (query)
          GROUP BY chunk_id ORDER BY score DESC LIMIT %(candidates)s) matching
), merged AS (
    SELECT chunk_id, coalesce(w.score, 0) AS word_score,
           coalesce(1.0 / (60 + m.rank), 0) + coalesce(2.0 / (60 + w.rank), 0) AS score
    FROM by_meaning m FULL JOIN by_words w USING (chunk_id)
)
SELECT c.chunk_id, c.content, c.heading, c.page, s.url, s.university, p.program, s.is_example,
       v.fetched_at, merged.word_score, merged.score
FROM merged
JOIN chunks c USING (chunk_id)
JOIN source_versions v USING (source_version_id)
JOIN sources s USING (source_id)
LEFT JOIN programs p USING (program_id)
-- The best 3 passages of each page or document come before the rest. Otherwise long
-- regulations fill every place and the short page with the answer is left out.
ORDER BY row_number() OVER (PARTITION BY s.source_id ORDER BY merged.score DESC, c.chunk_id) > 3,
         merged.score DESC, c.chunk_id
LIMIT %(limit)s"""


def _word_query(terms: Sequence[str]) -> str:
    """Words of one concept -> tsquery text. Only letters and digits of a term are used, so nothing in
    a question can act as an operator."""
    parts = []
    for term in terms:
        words = re.findall(r"[^\W_]+", term)
        if len(words) == 1 and len(words[0]) >= 5 and words[0].isalpha():
            parts.append(f"{words[0]}:*")  # Bewerbung also finds Bewerbungsunterlagen
        elif words:
            parts.append("(" + " <-> ".join(words) + ")")
    return " | ".join(parts)


def search_chunks(
    conn: Connection,
    *,
    embedding: Sequence[float],
    concepts: Sequence[Sequence[str]] = (),
    own_words: Sequence[str] = (),
    university: str | None = None,
    without_programs: Sequence[str] = (),
    limit: int,
    candidates: int = 30,
) -> list[dict]:
    """Chunks that are close in meaning or share words, current text of each source only."""
    return conn.execute(
        _HYBRID_SEARCH,
        {
            "embedding": _vector(embedding),
            "concepts": [text for concept in concepts if (text := _word_query(concept))],
            "own_words": list(own_words),
            "university": university,
            "without_programs": list(without_programs),
            "limit": limit,
            "candidates": candidates,
        },
    ).fetchall()
