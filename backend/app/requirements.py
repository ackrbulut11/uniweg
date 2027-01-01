"""Connects the stored requirements to the rules. The quote check lives here:
no value enters the database through any other path."""

import re
from datetime import date

from psycopg import Connection

from app import queries
from app.catalog import load_catalog
from app.domain.evidence import missing_from_quote
from app.domain.notation import NotationError, read
from app.domain.quotes import quote_in_source
from app.domain.ranking import Program
from app.domain.rules import Evidence, Requirement
from app.domain.values import parse_value
from app.language import t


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
    origin: str,
    ambiguous: bool = False,
    note: str | None = None,
    alternative_group: str | None = None,
    more_evidence: list[dict] | None = None,
    history_only: bool = False,
) -> int:
    """Stores a value as 'pending' and replaces the previous one for this field.

    value=None means the source does not state the requirement. history_only keeps
    the previous value in use and stores this one next to it, for the evaluation.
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
        if not history_only:
            queries.supersede_requirement(conn, program_id, field)
        return queries.insert_requirement(
            conn,
            program_id=program_id,
            field=field,
            value=parsed and parsed.model_dump(mode="json"),
            quote=quote,
            source_version_id=source_version_id,
            more_evidence=more_evidence or [],
            checked_at=checked_at,
            ambiguous=ambiguous,
            note=note,
            alternative_group=alternative_group,
            origin=origin,
            history_only=history_only,
        )


def prove(value, quotes: list[str], texts: list[dict]) -> dict:
    """What record_requirement stores as proof. Every quote must be in one of the
    texts of the program, and together they must contain the numbers of the value."""
    sources = [
        next((t for t in texts if quote_in_source(quote, t["content"])), None) for quote in quotes
    ]
    if not quotes or None in sources:
        raise RejectedValue(t("Alıntı bu programın kaynaklarında harfi harfine geçmiyor."))
    missing = value and missing_from_quote(value, "\n".join(quotes))
    if missing:
        raise RejectedValue(t("Alıntıda geçmiyor: {parts}.", parts=", ".join(missing)))
    return {
        "quote": quotes[0],
        "source_version_id": sources[0]["source_version_id"],
        "checked_at": min(s["checked_at"] for s in sources),
        "more_evidence": [
            {"quote": q, "url": s["url"]} for q, s in zip(quotes[1:], sources[1:], strict=True)
        ],
    }


def prove_absent(texts: list[dict]) -> dict:
    """"Not in the source" has no quote, only the date of the oldest page."""
    return {
        "quote": None,
        "source_version_id": None,
        "checked_at": min(t["checked_at"] for t in texts),
    }


def quotes_stand(row: dict, texts: list[dict]) -> bool:
    """Whether the pages still contain every quote of a stored value."""
    quotes = [row["quote"], *(more["quote"] for more in row["more_evidence"])]
    return all(any(quote_in_source(quote, t["content"]) for t in texts) for quote in quotes)


def withdraw_outdated(conn: Connection) -> list[str]:
    """An approval ends when its quote is gone from the page: somebody has to look again.
    Until then the value is "kontrol edilmedi" and decides nothing."""
    withdrawn = []
    for program in queries.list_programs(conn):
        if program["is_example"]:
            continue
        program_id = program["program_id"]
        texts = queries.list_program_texts(conn, program_id)
        for row in queries.list_current_requirements(conn, program["degree_level"]):
            approved = row["program_id"] == program_id and row["review_status"] == "approved"
            if approved and row["quote"] and not quotes_stand(row, texts):
                queries.set_review_status(conn, row["requirement_id"], "pending")
                withdrawn.append(f"{program_id}/{row['field']}")
    return withdrawn


def correct_requirement(
    conn: Connection,
    program_id: str,
    field: str,
    text: str,
    quote: str | None,
    separate: bool = False,
) -> None:
    """Stores a value a person typed. It needs a real quote like any other value, and
    it is approved at once, because the person is the reviewer. A blank line separates
    two quotes. separate=True ends an either-or with another requirement."""
    degree = queries.get_program_degree(conn, program_id)
    try:
        spec = load_catalog().field(degree, field)
    except KeyError as error:
        raise RejectedValue(t("Böyle bir program ya da alan yok.")) from error
    try:
        reading = read(spec.kind, text, load_catalog().target_intake)
    except NotationError as error:
        raise RejectedValue(str(error)) from error

    texts = queries.list_program_texts(conn, program_id)
    if reading.state == "absent":
        proof = prove_absent(texts)
    else:
        quotes = [part.strip() for part in re.split(r"\n\s*\n", quote or "") if part.strip()]
        proof = prove(reading.value, quotes, texts)
    current = queries.get_current_requirement(conn, program_id, field)
    with conn.transaction():
        requirement_id = record_requirement(
            conn,
            program_id=program_id,
            field=field,
            value=reading.value and reading.value.model_dump(mode="json"),
            **proof,
            ambiguous=reading.state == "ambiguous",
            alternative_group=None if separate or not current else current["alternative_group"],
            origin="manual",
        )
        queries.set_review_status(conn, requirement_id, "approved")


def to_requirement(row: dict, degree_level: str) -> Requirement:
    spec = load_catalog().field(degree_level, row["field"])
    evidence = None
    if row["quote"] and row["url"]:
        evidence = Evidence(
            quote=row["quote"],
            url=row["url"],
            checked_at=row["checked_at"],
            more=row["more_evidence"],
        )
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


def _absence_is_approved(requirement: Requirement) -> bool:
    return (
        requirement.value is None
        and not requirement.ambiguous
        and requirement.review_status == "approved"
    )


def load_programs(conn: Connection, degree_level: str) -> list[Program]:
    """Programs with every field of their degree, including fields without data."""
    by_program: dict[str, dict[str, dict]] = {}
    for row in queries.list_current_requirements(conn, degree_level):
        by_program.setdefault(row["program_id"], {})[row["field"]] = row

    programs = []
    for program in queries.list_shown_programs(conn, degree_level):
        rows = by_program.get(program["program_id"], {})
        requirements = []
        for spec in load_catalog().degrees[degree_level].fields:
            requirement = to_requirement(rows[spec.key], degree_level) if spec.key in rows else None
            if requirement and not (spec.optional and _absence_is_approved(requirement)):
                requirements.append(requirement)
            elif not spec.optional:
                requirements.append(
                    Requirement(
                        field=spec.key, label=spec.label, kind=spec.kind, review_status="absent"
                    )
                )
        programs.append(Program(**program, requirements=requirements))
    return programs
