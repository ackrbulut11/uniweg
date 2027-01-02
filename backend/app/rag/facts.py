"""Values of the approved table that a question is about, as sources for the answer.

They are safer than a page: a person has compared each one with its quote.
"""

from langchain_core.documents import Document
from psycopg import Connection

from app import queries
from app.catalog import load_catalog
from app.domain import text
from app.domain.contradictions import differing_sentence
from app.domain.values import parse_value
from app.language import t
from app.rag.query import understand


def approved_facts(conn: Connection, question: str) -> list[Document]:
    understood = understand(question)
    if not understood.fields:
        return []
    scopes = [vars(target) for target in understood.targets] or [{}]
    rows = [row for scope in scopes for row in queries.list_shown_requirements(conn, **scope)]
    return [
        as_document(row, rows)
        for row in rows
        if row["field"] in understood.fields and is_usable(row)
    ]


def is_usable(row: dict) -> bool:
    return row["review_status"] == "approved" and row["value"] is not None and not row["ambiguous"]


def _label(row: dict) -> str:
    return t(load_catalog().field(row["degree_level"], row["field"]).label)


def _value(row: dict):
    kind = load_catalog().field(row["degree_level"], row["field"]).kind
    return kind, parse_value(kind, row["value"])


def _alternatives(row: dict, rows: list[dict]) -> str:
    """The other side of an OR requirement. Without it the value would look mandatory."""
    others = [
        f"{_label(other)}: {text.describe(*_value(other)) if is_usable(other) else t('kontrol edilmedi')}"
        for other in rows
        if row["alternative_group"]
        and other["program_id"] == row["program_id"]
        and other["alternative_group"] == row["alternative_group"]
        and other["field"] != row["field"]
    ]
    if not others:
        return ""
    return " " + t("(bunun yerine şu da yeter: {others})", others=", ".join(others))


def as_document(row: dict, rows: list[dict]) -> Document:
    """rows: the other requirements, among them the alternatives to this one."""
    alternatives = _alternatives(row, rows)
    value_text = text.describe(*_value(row)) + alternatives
    return Document(
        page_content=f"{_label(row)}: {value_text}\nAlıntı: {row['quote']}",
        metadata={
            "university": row["university"],
            "program": row["program"],
            "heading": _label(row),
            "page": None,
            "url": row["url"],
            "is_example": row["is_example"],
            "fetched_at": row["checked_at"],
            "value_text": value_text,
            "alternatives": alternatives,
            "quote": row["quote"],
            "field": row["field"],
            "value": _value(row),
        },
    )


def find_conflicts(facts: list[Document], pages: list[Document]) -> list[tuple[int, int, str]]:
    """(index of the fact, index of the page, sentence that states something else)"""
    conflicts = []
    for i, fact in enumerate(facts):
        kind, value = fact.metadata["value"]
        for j, page in enumerate(pages):
            same_university = page.metadata["university"] == fact.metadata["university"]
            if not same_university or page.metadata["program"] not in (
                None,
                fact.metadata["program"],
            ):
                continue
            sentence = differing_sentence(
                fact.metadata["field"], kind, value, page.page_content, page.metadata["heading"]
            )
            if sentence:
                conflicts.append((i, j, sentence))
    return conflicts
