"""Answers "which programs ask for less than IELTS 6.5?" from the approved table.

A search finds passages that sound like the question and a language model compares numbers
badly, so here the code compares. No model is asked. Anything this module does not fully
understand, such as two numbers or a "not", goes the normal way.
"""

import operator
import re
from dataclasses import dataclass
from decimal import Decimal

from psycopg import Connection

from app import queries
from app.catalog import load_catalog
from app.domain import text
from app.domain.values import LanguageValue, parse_value
from app.language import t
from app.rag.ask import Answer, Passage
from app.rag.facts import as_document, is_usable
from app.rag.query import folded, understand

_COMPARE = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
_NAMES = {"ielts": "IELTS", "toefl_ibt_120": "TOEFL iBT", "toefl_ibt_6": "TOEFL iBT (1-6)"}
MAX_NAMED = 5  # more programs without a score are only counted

# All patterns see the folded question: lower case, without accents ("üstü" is "ustu").
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_ASKS_FOR_PROGRAMS = re.compile(
    r"\b(?:bolum|program|universite|okul|hangi|neler|listele|studieng|hochschul|universitat|welche"
    r"|universit|course|which|list\b)"
)
_NEGATED = re.compile(r"\b(?:degil|olmayan|olmasin|istemeyen|nicht|kein\w*|not|no|without|ohne)\b")
_DEGREES = {
    "doctorate": re.compile(r"\b(?:doktora|phd|promotion|doctora|doktorand)"),
    "master": re.compile(r"\b(?:yuksek lisans|master)"),
    "bachelor": re.compile(r"(?<!yuksek )\blisans|\bbachelor"),
}
# What may stand between the number and the comparison: "6.5'in", "6.5 IELTS puanından".
_ENDING = r"(?:['’`´]?[a-z]+)?"
_UNIT = rf"(?:\s+(?:ielts|toefl|ibt|puan|skor|punkte|points?|score){_ENDING})*"
_AFTER = [
    ("<=", r"\s+(?:ve(?:ya)?|ya da|oder|or|and|und)\s+(?:daha\s+)?(?:alti|asagi|dusuk|az\b|weniger|niedriger|darunter|less|lower|below|under)"),
    (">=", r"\s+(?:ve(?:ya)?|ya da|oder|or|and|und)\s+(?:daha\s+)?(?:ustu|uzeri|yukari|yuksek|fazla|mehr|hoher|daruber|more|higher|above|over)"),
    ("<=", r"\s+kadar\b"),
    ("<", r"\s+(?:daha\s+)?(?:alti|asagi|dusuk|az\b)"),
    (">", r"\s+(?:daha\s+)?(?:ustu|uzeri|yukari|yuksek|fazla)"),
]
_BEFORE = [
    ("<=", r"en fazla|en cok|maksimum|maximal|maximum|max\.?|hochstens|at most|up to"),
    (">=", r"en az|minimum|min\.?|mindestens|at least"),
    ("<", r"unter|weniger als|niedriger als|below|under|less than|lower than"),
    (">", r"uber|mehr als|hoher als|above|over|more than|higher than"),
]


@dataclass(frozen=True)
class ScoreLimit:
    test: str  # as in app/domain/values.py
    sign: str  # a key of _COMPARE
    score: Decimal
    degree: str | None = None

    def fits(self, score: Decimal | int) -> bool:
        return _COMPARE[self.sign](score, self.score)


def read_limit(question: str) -> ScoreLimit | None:
    """The limit in a question that asks for a list of programs, or None."""
    words = folded(question)
    numbers = _NUMBER.findall(words)
    tests = [name for name in ("ielts", "toefl") if name in words]
    if len(numbers) != 1 or len(tests) != 1:
        return None
    if not _ASKS_FOR_PROGRAMS.search(words) or _NEGATED.search(words):
        return None
    understood = understand(question)
    # A named university or another requirement would be left out of the list silently.
    if understood.targets or understood.fields - {"english", "german"}:
        return None
    sign = _sign(words, re.escape(numbers[0]))
    score = Decimal(numbers[0].replace(",", "."))
    test = tests[0]
    if test == "toefl":
        # The two scales do not overlap in practice: nobody asks for 6 of 120 points.
        test = "toefl_ibt_6" if score <= 6 else "toefl_ibt_120"
    if sign is None or score > (9 if test == "ielts" else 120):
        return None
    degrees = [degree for degree, pattern in _DEGREES.items() if pattern.search(words)]
    return ScoreLimit(test, sign, score, degrees[0] if len(degrees) == 1 else None)


def _sign(words: str, number: str) -> str | None:
    for sign, pattern in _AFTER:
        if re.search(rf"{number}{_ENDING}{_UNIT}{pattern}", words):
            return sign
    for sign, pattern in _BEFORE:
        if re.search(rf"\b(?:{pattern}){_UNIT}\s+{number}", words):
            return sign
    return None


def _heading(limit: ScoreLimit) -> str:
    values = {"score": text.number(limit.score), "test": _NAMES[limit.test]}
    match limit.sign:
        case "<":
            return t("{score} puanın altında {test} isteyen programlar", **values)
        case "<=":
            return t("En fazla {score} puan {test} isteyen programlar", **values)
        case ">":
            return t("{score} puanın üstünde {test} isteyen programlar", **values)
    return t("En az {score} puan {test} isteyen programlar", **values)


def answer_by_score(conn: Connection, question: str) -> Answer | None:
    limit = read_limit(question)
    if limit is None:
        return None
    degrees = [limit.degree] if limit.degree else list(load_catalog().degrees)
    programs = [p for degree in degrees for p in queries.list_shown_programs(conn, degree)]
    rows = queries.list_shown_requirements(conn)
    english = {r["program_id"]: r for r in rows if r["field"] == "english" and is_usable(r)}

    fitting, not_required, unknown = [], [], []
    for program in programs:
        name = f"{program['university']}, {program['program']}"
        row = english.get(program["program_id"])
        value = row and parse_value("language", row["value"])
        score = value and _score(value, limit.test)
        if value and not value.required:
            not_required.append(name)
        elif score is None:
            unknown.append(name)
        elif limit.fits(score):
            fitting.append((score, name, as_document(row, rows)))
    fitting.sort(key=lambda found: found[:2])

    lines = []
    if fitting:
        lines.append(f"{_heading(limit)}:")
        lines += [
            f"{name}: {text.number(score)}{doc.metadata['alternatives']} [{number}]"
            for number, (score, name, doc) in enumerate(fitting, start=1)
        ]
    else:
        lines.append(f"{_heading(limit)}: {t('onaylı değerler arasında yok')}.")
    if not_required and limit.sign in ("<", "<="):
        lines.append(f"{t('İngilizce belgesi istemeyenler')}: {'; '.join(not_required)}.")
    if unknown:
        label = t("Onaylı {test} puanı olmadığı için listeye katılmayan program sayısı", test=_NAMES[limit.test])
        names = f" ({'; '.join(unknown)})" if len(unknown) <= MAX_NAMED else ""
        lines.append(f"{label}: {len(unknown)}{names}.")
    return Answer(
        found=True,
        answer="\n".join(lines),
        removed_claims=0,
        fake_model=False,
        conflicts=[],
        passages=[
            Passage(
                number=number,
                content=doc.metadata["quote"],
                cited=True,
                **{k: v for k, v in doc.metadata.items() if k in Passage.model_fields},
            )
            for number, (_, _, doc) in enumerate(fitting, start=1)
        ],
    )


def _score(value: LanguageValue, test: str) -> Decimal | int | None:
    """The lowest accepted score in this test. None if the program names no score for it."""
    scores = [
        cert.overall if cert.test == "ielts" else cert.total
        for cert in value.accepted
        if cert.test == test
    ]
    return min(scores, default=None)
