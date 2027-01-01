"""Puts the answers of the key that a person approved into the database.

    uv run python -m app.approved

The values come from data/answer_key/<degree>.yaml, their quotes and notes from
data/answer_key/<degree>-evidence.yaml. Each value passes the same quote check as the
ones a model extracts. A value that is already approved in the app is left alone; only
its note is brought up to date, as long as the key has the same value.
"""

import sys

import psycopg
import yaml
from psycopg import Connection
from psycopg.rows import dict_row

from app import queries
from app.catalog import load_catalog
from app.domain.evidence import missing_from_quote
from app.domain.notation import NotationError, read
from app.domain.quotes import quote_in_source
from app.evaluation.answer_key import ANSWER_KEY_DIR, AnswerKeyError, Expected, read_answer_key
from app.requirements import RejectedValue, record_requirement
from app.settings import get_settings


def load_approved(
    conn: Connection, key: dict[str, dict[str, Expected | None]], evidence: dict[str, dict]
) -> list[str]:
    """Stores all values or, when one of them is not proven, none."""
    stored = []
    with conn.transaction():
        for program_id, answers in key.items():
            given = evidence.get(program_id) or {}
            texts = queries.list_program_texts(conn, program_id)
            if not texts:
                raise RejectedValue(f"{program_id}: sayfa metni yok, önce app.sources.fetch")
            extra = {field: _own_value(program_id, field, given) for field in given.keys() - answers}
            for field, answer in (answers | extra).items():
                if answer is None:
                    continue
                current = queries.get_current_requirement(conn, program_id, field)
                if current and current["review_status"] == "approved":
                    note = (given.get(field) or {}).get("note")
                    if note and _same_value(current, answer):
                        queries.set_note(conn, current["requirement_id"], note)
                    continue
                _store(conn, program_id, field, answer, given.get(field) or {}, texts)
                stored.append(f"{program_id}/{field}")
    return stored


def differing(conn: Connection, key: dict[str, dict[str, Expected | None]]) -> list[str]:
    """Fields where the app still has another value than the key."""
    found = []
    for program_id, answers in key.items():
        for field, answer in answers.items():
            current = queries.get_current_requirement(conn, program_id, field)
            if answer is None or current is None:
                continue
            if not _same_value(current, answer):
                found.append(f"{program_id}/{field}")
    return found


def _same_value(current: dict, answer: Expected) -> bool:
    value = answer.value and answer.value.model_dump(mode="json")
    return (current["value"], current["ambiguous"]) == (value, answer.state == "ambiguous")


def _own_value(program_id: str, field: str, given: dict) -> Expected:
    """Optional fields are not part of the key, so their value stands with the quote."""
    catalog = load_catalog()
    for degree in catalog.degrees.values():
        for spec in degree.fields:
            if spec.key == field and "value" in given[field]:
                return Expected(*read(spec.kind, given[field]["value"], catalog.target_intake))
    raise RejectedValue(f"{program_id}/{field}: bu alan cevap anahtarında yok")


def _store(
    conn: Connection, program_id: str, field: str, answer: Expected, given: dict, texts: list[dict]
) -> None:
    quotes = [] if answer.state == "absent" else given.get("quote") or []
    sources = [
        next((t for t in texts if quote_in_source(quote, t["content"])), None) for quote in quotes
    ]
    if None in sources or (not quotes and answer.state != "absent"):
        raise RejectedValue(f"{program_id}/{field}: alıntı kaynakta yok")
    # A few values need two pages, for example the level on one and the score on the other.
    missing = answer.value and missing_from_quote(answer.value, "\n".join(quotes))
    if missing:
        raise RejectedValue(f"{program_id}/{field}: alıntıda geçmiyor: {', '.join(missing)}")
    source = sources[0] if sources else None
    requirement_id = record_requirement(
        conn,
        program_id=program_id,
        field=field,
        value=answer.value and answer.value.model_dump(mode="json"),
        quote=quotes[0] if quotes else None,
        source_version_id=source and source["source_version_id"],
        checked_at=source["checked_at"] if source else min(t["checked_at"] for t in texts),
        ambiguous=answer.state == "ambiguous",
        note=given.get("note"),
        alternative_group="language" if answer.has_alternative else None,
        origin="manual",
    )
    queries.set_review_status(conn, requirement_id, "approved")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    with psycopg.connect(
        get_settings().database_url, row_factory=dict_row, autocommit=True
    ) as conn:
        for degree in load_catalog().degrees:
            path = ANSWER_KEY_DIR / f"{degree}-evidence.yaml"
            if not path.exists():
                continue
            try:
                key = read_answer_key(ANSWER_KEY_DIR / f"{degree}.yaml", degree)
                stored = load_approved(conn, key, yaml.safe_load(path.read_text(encoding="utf-8")))
            except (AnswerKeyError, NotationError, RejectedValue) as error:
                sys.exit(f"{degree}: hiçbir değer yazılmadı.\n{error}")
            print(f"{degree}: {len(stored)} onaylı değer yazıldı")
            for name in differing(conn, key):
                print(f"  {name}: uygulamadaki değer anahtardan farklı, Kontrol sayfasından düzelt")


if __name__ == "__main__":
    main()
