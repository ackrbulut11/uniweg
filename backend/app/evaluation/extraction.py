"""Compares what the model extracted with the answer key.

    uv run python -m app.evaluation.extraction

Only the model's own answers count, also when a person corrected them afterwards.
"""

import sys
from dataclasses import dataclass

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row

from app import queries
from app.catalog import load_catalog
from app.domain import text
from app.domain.quotes import quote_in_source
from app.domain.values import parse_value
from app.evaluation.answer_key import (
    ANSWER_KEY_DIR,
    AnswerKeyError,
    Expected,
    read_answer_key,
)
from app.settings import get_settings


@dataclass(frozen=True)
class FieldScore:
    program_id: str
    field: str
    correct: bool | None  # None: two free texts, only a person can compare them
    expected: str
    extracted: str


def _comparable(value):
    """Order of certificates, areas and dates has no meaning. Whether the source names
    the year is shown to the user but is not part of the value."""
    if isinstance(value, dict):
        return {k: _comparable(v) for k, v in value.items() if k != "year_stated"}
    if isinstance(value, list):
        return sorted((_comparable(item) for item in value), key=repr)
    return value


def _normalized(value) -> dict:
    # Grades and scores: 2.50 and 2.5 are the same number.
    return _comparable(value.model_dump())


def _is_correct(expected: Expected, row: dict | None, kind: str) -> bool | None:
    if row is None:
        return False
    failed_checks = row["ambiguous"] and row["quote"] is None
    if failed_checks:
        return False
    if expected.state == "ambiguous":
        return row["ambiguous"]
    if row["ambiguous"]:
        return False
    if expected.state == "absent":
        return row["value"] is None
    if kind == "text" and row["value"] is not None:
        return None
    return (
        row["value"] is not None
        and _normalized(parse_value(kind, row["value"])) == _normalized(expected.value)
        and bool(row["alternative_group"]) == expected.has_alternative
    )


def _describe_expected(expected: Expected, kind: str) -> str:
    if expected.state != "value":
        return {"absent": "kaynakta yok", "ambiguous": "yoruma açık"}[expected.state]
    suffix = " (öteki dil de olur)" if expected.has_alternative else ""
    return text.describe(kind, expected.value) + suffix


def _describe_row(row: dict | None, kind: str) -> str:
    if row is None:
        return "hiç çıkarılmadı"
    if row["value"] is None:
        return row["note"] or "yoruma açık" if row["ambiguous"] else "kaynakta yok"
    described = text.describe(kind, parse_value(kind, row["value"]))
    described += " (öteki dil de olur)" if row["alternative_group"] else ""
    return f"{described} [yoruma açık]" if row["ambiguous"] else described


def compare(key: dict[str, dict[str, Expected]], rows: list[dict]) -> list[FieldScore]:
    by_field = {(row["program_id"], row["field"]): row for row in rows}
    kinds = {s.key: s.kind for d in load_catalog().degrees.values() for s in d.fields}
    return [
        FieldScore(
            program_id,
            field,
            _is_correct(expected, by_field.get((program_id, field)), kinds[field]),
            _describe_expected(expected, kinds[field]),
            _describe_row(by_field.get((program_id, field)), kinds[field]),
        )
        for program_id, answers in key.items()
        for field, expected in answers.items()
    ]


def _report(conn: Connection, degree_level: str) -> None:
    path = ANSWER_KEY_DIR / f"{degree_level}.yaml"
    if not path.exists():
        return
    print(f"\n{load_catalog().degrees[degree_level].label}")
    key = read_answer_key(path, degree_level)
    answers = [answer for entry in key.values() for answer in entry.values()]
    filled = sum(answer is not None for answer in answers)
    if filled < len(answers):
        print(f"Cevap anahtarı {filled}/{len(answers)} dolu. Doğruluk hesaplanmadı.")
        return
    rows = queries.list_extracted(conn)
    scores = compare(key, rows)
    for score in scores:
        if not score.correct:
            verdict = "YANLIŞ" if score.correct is False else "SEN KARŞILAŞTIR"
            print(f"  {verdict} {score.program_id}/{score.field}")
            print(f"         beklenen: {score.expected}")
            print(f"         çıkarılan: {score.extracted}")
    judged = [score.correct for score in scores if score.correct is not None]
    print(f"Doğru: {sum(judged)}/{len(judged)}")
    if len(judged) < len(scores):
        print(f"Yazıyla anlatılan, elle karşılaştırılacak: {len(scores) - len(judged)}")
    with_value = [r for r in rows if r["program_id"] in key and r["value"] is not None]
    proven = sum(quote_in_source(r["quote"], r["content"]) for r in with_value)
    print(f"Alıntısı kaynakta olan değer: {proven}/{len(with_value)}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    with psycopg.connect(get_settings().database_url, row_factory=dict_row) as conn:
        for degree_level in load_catalog().degrees:
            try:
                _report(conn, degree_level)
            except AnswerKeyError as error:
                sys.exit(f"Cevap anahtarı okunamadı:\n{error}")


if __name__ == "__main__":
    main()
