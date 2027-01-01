"""Finds a sentence on a page that states another value than the approved one.

Plain Python, because a language model must not compare numbers or dates. It looks only
at sentences that name the topic, so it misses some contradictions rather than warning
about every other number on the page. A person decides which value is right.
"""

import re

from app.domain.evidence import MONTH_NAMES, missing_from_quote, numbers_in

_MONEY = re.compile(r"(?:€|\beuros?\b)", re.IGNORECASE)
_NO_FEES = re.compile(r"\b(?:no|keine)\b[^.]{0,20}(?:tuition|studiengebühr)", re.IGNORECASE)
_LEVEL = re.compile(r"\b[ABC][12]\b")
_GRADE = re.compile(r"(?<![\d.,])[1-4][.,]\d(?![\d.,]*\d)")
_AT_LEAST_ECTS = re.compile(
    r"(?:mindestens|at least|minimum of)\s+(\d{3})\s*(?:ECTS|CP|LP|Leistungspunkte|credit)",
    re.IGNORECASE,
)
_ANY_MONTH = "|".join(name for names in MONTH_NAMES for name in names)
_DATE = re.compile(
    rf"\d{{1,2}}\.\s?\d{{1,2}}\.|\d{{1,2}}(?:\.|st|nd|rd|th)?\s+(?:{_ANY_MONTH})\b"
    rf"|\b(?:{_ANY_MONTH})\s+\d{{1,2}}\b",
    re.IGNORECASE,
)
_SUMMER = re.compile(r"sommersemester|summer (?:semester|term)|\bSS\b", re.IGNORECASE)
_WINTER = re.compile(r"wintersemester|winter (?:semester|term)|\bWS\b", re.IGNORECASE)

MAX_MONTHS_APART = 3

# What a sentence, or the heading right above it, must name and must not name.
_TOPICS = {
    "tuition_non_eu": (
        r"tuition|studiengebühr",
        r"semesterbeitrag|semester (?:fee|contribution)|application fee|bearbeitung|scholarship|stipend"
        r"|between|zwischen|:$",
    ),
    "application_deadline": (
        r"bewerbungsfrist|bewerbungsschluss|bewerbungszeitraum|deadline|application period",
        r"nachreich|nachgereicht|submit(?:ted)? later|immatrikul|enrol|rückmeld",
    ),
    "application_start": (
        r"bewerbungszeitraum|application period|bewerbung ist ab|applications? open",
        r"nachreich|immatrikul|enrol|rückmeld",
    ),
    "min_grade": (r"note\b|grade", r"notenstufe|ielts|toefl|testdaf|dsh|englisch|english|deutsch|german"),
    "english": (r"englisch|english", r"deutsch|german"),
    "german": (r"deutsch|german", r"englisch|english"),
    "total_ects": (r"bachelor|undergraduate|abschluss", r"master"),
}


def differing_sentence(field: str, kind: str, value, text: str, heading: str) -> str | None:
    """The first sentence about this field that has a value, but not the approved one."""
    if field not in _TOPICS or _states(kind, value, text):
        return None
    topic, other = (re.compile(pattern, re.IGNORECASE) for pattern in _TOPICS[field])
    under_topic = topic.search(heading.split(" > ")[-1]) is not None
    for sentence in _sentences(text):
        if not (under_topic or topic.search(sentence)) or other.search(sentence):
            continue
        if _states_another(kind, value, sentence):
            return sentence
    return None


def _states(kind: str, value, text: str) -> bool:
    """Whether the approved value itself is in the text."""
    match kind:
        case "tuition":
            amount = value.eur_per_semester
            return amount is not None and amount in numbers_in(text)
        case "grade":
            return value.max_grade is None or value.max_grade in numbers_in(text)
        case "language":
            return bool(_levels(value) & set(_LEVEL.findall(text)))
        case "ects":
            return value.min_ects in numbers_in(text)
        case "start_date" | "deadline":
            return not value.entries or not missing_from_quote(value, text)
    return True


def _states_another(kind: str, value, sentence: str) -> bool:
    match kind:
        case "tuition":
            if _NO_FEES.search(sentence):
                return value.charged and not re.search(r"\bE[UW]R?\b", sentence)
            has_amount = bool(_MONEY.search(sentence) and numbers_in(sentence))
            return has_amount and (not value.charged or value.eur_per_semester is not None)
        case "grade":
            return _GRADE.search(sentence) is not None
        case "language":
            # Without a level in the approved value there is nothing to compare.
            comparable = not value.required or _levels(value)
            return bool(comparable and _LEVEL.search(sentence))
        case "ects":
            return _AT_LEAST_ECTS.search(sentence) is not None
        case "start_date" | "deadline":
            this, other = _WINTER, _SUMMER
            if value.intake.endswith("summer"):
                this, other = other, this
            if other.search(sentence) and not this.search(sentence):
                return False
            # Further away than this it is the date of the other semester.
            months = [entry.date.month for entry in value.entries]
            return any(
                min((found - month) % 12, (month - found) % 12) <= MAX_MONTHS_APART
                for found in _months(sentence)
                for month in months
            )
    return False


def _months(sentence: str) -> list[int]:
    months = []
    for date in _DATE.findall(sentence):
        if numeric := re.fullmatch(r"\d{1,2}\.\s?(\d{1,2})\.", date):
            months.append(int(numeric[1]))
        else:
            word = re.search(r"[^\W\d]{3,}$|^[^\W\d]{3,}", date)[0].lower()
            months += [i for i, names in enumerate(MONTH_NAMES, start=1) if word in names]
    return months


def _levels(value) -> set[str]:
    return {cert.level for cert in value.accepted if cert.test == "cefr"}


def _sentences(text: str) -> list[str]:
    # A single line break comes from the layout, unless a list item or a table row starts.
    lines = re.sub(r"(?<!\n)\n(?!\n|- |\|)", " ", text).split("\n")
    sentences = []
    for line in lines:
        # Not after a digit or a short form: "15. Juli", "z. B. Informatik".
        sentences += re.split(r"(?<=[^\W\d]{3}[.!?])\s+(?=[A-ZÄÖÜ(])", line.strip())
    return [sentence for sentence in sentences if sentence]
