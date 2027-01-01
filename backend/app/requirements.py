"""Connects the stored requirements to the rules. The quote check lives here:
no value enters the database through any other path."""

from datetime import date

from psycopg import Connection

from app import queries
from app.catalog import load_catalog
from app.domain.quotes import quote_in_source
from app.domain.ranking import Program
from app.domain.rules import Evidence, Requirement
from app.domain.values import parse_value


class RejectedValue(ValueError):
    """The value has no valid quote, or does not fit its field."""


def record_requirement(
    conn: Connection,
    *,
    program_id: str,
    field: str,
    value: dict | None,
    quote: str | None,
    source_version_id: int | None,
    checked_at: date,
    ambiguous: bool = False,
    note: str | None = None,
    alternative_group: str | None = None,
) -> int:
    """Stores a value as 'pending' and replaces the previous one for this field.

    value=None means the source does not state the requirement.
    """
    degree = queries.get_program_degree(conn, program_id)
    if degree is None:
        raise RejectedValue(f"unknown program {program_id!r}")
    try:
        spec = load_catalog().field(degree, field)
        parsed = None if value is None else parse_value(spec.kind, value)
    except (KeyError, ValueError) as error:
        raise RejectedValue(f"{program_id}/{field}: {error}") from error

    if value is not None and (quote is None or source_version_id is None):
        raise RejectedValue(f"{program_id}/{field}: a value needs a quote and a source")
    if quote is not None:
        source = source_version_id and queries.get_source_content(conn, source_version_id)
        if not source or not quote_in_source(quote, source):
            raise RejectedValue(f"{program_id}/{field}: the quote is not in the source text")

    with conn.transaction():
        queries.supersede_requirement(conn, program_id, field)
        return queries.insert_requirement(
            conn,
            program_id=program_id,
            field=field,
            value=parsed and parsed.model_dump(mode="json"),
            quote=quote,
            source_version_id=source_version_id,
            checked_at=checked_at,
            ambiguous=ambiguous,
            note=note,
            alternative_group=alternative_group,
        )


def to_requirement(row: dict, degree_level: str) -> Requirement:
    spec = load_catalog().field(degree_level, row["field"])
    evidence = None
    if row["quote"] and row["url"]:
        evidence = Evidence(quote=row["quote"], url=row["url"], checked_at=row["checked_at"])
    return Requirement(
        field=spec.key,
        label=spec.label,
        kind=spec.kind,
        value=None if row["value"] is None else parse_value(spec.kind, row["value"]),
        review_status=row["review_status"],
        ambiguous=row["ambiguous"],
        note=row["note"],
        alternative_group=row["alternative_group"],
        evidence=evidence,
    )


def load_programs(conn: Connection, degree_level: str) -> list[Program]:
    """Programs with every field of their degree, including fields without data."""
    by_program: dict[str, dict[str, dict]] = {}
    for row in queries.list_current_requirements(conn, degree_level):
        by_program.setdefault(row["program_id"], {})[row["field"]] = row

    programs = []
    for program in queries.list_programs(conn, degree_level):
        rows = by_program.get(program["program_id"], {})
        requirements = []
        for spec in load_catalog().degrees[degree_level].fields:
            if spec.key in rows:
                requirements.append(to_requirement(rows[spec.key], degree_level))
            elif not spec.optional:
                requirements.append(
                    Requirement(
                        field=spec.key, label=spec.label, kind=spec.kind, review_status="absent"
                    )
                )
        programs.append(Program(**program, requirements=requirements))
    return programs
