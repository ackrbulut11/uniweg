"""Checks that a quote contains the numbers and dates of the value taken from it.

quotes.py makes sure the quote is real. This makes sure it also says what is claimed.
"""

import re
from decimal import Decimal

from app.domain import text
from app.domain.values import DateValue, TextValue, UniAssistValue

MONTH_NAMES = [
    ("januar", "january", "jan"),
    ("februar", "february", "feb"),
    ("märz", "march", "mar", "mär"),
    ("april", "apr"),
    ("mai", "may"),
    ("juni", "june", "jun"),
    ("juli", "july", "jul"),
    ("august", "aug"),
    ("september", "sept", "sep"),
    ("oktober", "october", "okt", "oct"),
    ("november", "nov"),
    ("dezember", "december", "dez", "dec"),
]

_NUMBER = r"\d+(?:[.,]\d+)*"

_MONTHS_BY_NAME = {
    name: month
    for month, names in enumerate(MONTH_NAMES, start=1)
    for name in (*names, text.MONTHS[month - 1].lower())
}
_MONTH = rf"({'|'.join(sorted(_MONTHS_BY_NAME, key=len, reverse=True))})\b"
_DAY = r"(?<![\d.,])(\d{1,2})"
_DAY_MONTH = re.compile(  # "15. Juli", "15th of July", and both days of "1. bis 15. Juli"
    rf"(?:{_DAY}\.?\s*(?:-|–|bis|to|and|und)\s*)?{_DAY}(?:\.|st|nd|rd|th)?\s*(?:of\s+)?{_MONTH}", re.I
)
_MONTH_DAY = re.compile(  # "July 15", but not the 15 of "1. Mai 15. Juli"
    rf"\b{_MONTH}\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?(?![\d]|\.\s?\w)", re.I
)
_FIGURES = re.compile(r"(?<![\d.,])(\d{1,2})\.\s?(\d{1,2})(?:\.|(?!\d))")


_UNI_ASSIST = re.compile(r"uni-?\s?assist", re.I)
_VPD = re.compile(r"\bVPD|Vorprüfungsdokument|preliminary (review )?documentation", re.I)


def missing_from_quote(value, quote: str) -> list[str]:
    """The parts of the value that the quote does not contain. Empty means it fits.

    Only the wording of the parts depends on the language of the request."""
    if isinstance(value, DateValue):
        return _missing_dates(value, quote)
    if isinstance(value, UniAssistValue):
        # Only what is claimed to be needed: "apply in our portal" does show that it is not.
        claims = [("uni-assist", value.uni_assist, _UNI_ASSIST), ("VPD", value.vpd, _VPD)]
        return [name for name, needed, words in claims if needed and not words.search(quote)]
    if isinstance(value, TextValue):
        tokens = re.findall(_NUMBER, value.text)
        return [t for t in dict.fromkeys(tokens) if not numbers_in(t) & numbers_in(quote)]
    numbers, words = numbers_in(quote), set(re.findall(r"\w+", quote.upper()))
    missing = [text.number(n) for n in _claimed_numbers(value) if Decimal(n) not in numbers]
    missing += [
        cert.level
        for cert in getattr(value, "accepted", [])
        if cert.test == "cefr" and cert.level not in words
    ]
    return list(dict.fromkeys(missing))


def _claimed_numbers(value) -> list:
    numbers = [
        getattr(value, name, None) for name in ("max_grade", "min_ects", "eur_per_semester")
    ]
    numbers += [area.min_ects for area in getattr(value, "areas", [])]
    for cert in getattr(value, "accepted", []):
        match cert.test:
            case "testdaf":
                numbers += [cert.reading, cert.listening, cert.writing, cert.speaking]
            case "dsh":
                numbers.append(cert.level)
            case "ielts":
                numbers.append(cert.overall)
            case "toefl_ibt_120" | "toefl_ibt_6":
                numbers.append(cert.total)
    return [n for n in numbers if n is not None]


def numbers_in(quote: str) -> set[Decimal]:
    """The numbers in a text. 4.000 and 4,000 are four thousand, 2.5 and 2,5 are two and a half."""
    found = set()
    for token in re.findall(_NUMBER, quote):
        parts = re.split(r"[.,]", token)
        if len(parts) > 1 and all(len(part) == 3 for part in parts[1:]):
            found.add(Decimal("".join(parts)))
        elif len(parts) <= 2:
            found.add(Decimal(".".join(parts)))
    return found


def dates_in(quote: str) -> set[tuple[int, int]]:
    """(day, month) of every date in a text, in figures or words."""
    found = {(int(day), int(month)) for day, month in _FIGURES.findall(quote)}
    lower = quote.replace("İ", "i").lower()
    for first, day, name in _DAY_MONTH.findall(lower):
        found |= {(int(d), _MONTHS_BY_NAME[name]) for d in (first, day) if d}
    found |= {(int(day), _MONTHS_BY_NAME[name]) for name, day in _MONTH_DAY.findall(lower)}
    return found


def years_in(quote: str) -> set[int]:
    """Two digits are a year only in "2026/27" and "15.07.27"."""
    short = re.findall(r"20\d\d\s?/\s?(\d\d)(?!\d)|\d\.\d{1,2}\.(\d\d)(?!\d)", quote)
    years = {int(year) for year in re.findall(r"(?<!\d)20\d\d(?!\d)", quote)}
    return years | {2000 + int(a or b) for a, b in short}


def _missing_dates(value: DateValue, quote: str) -> list[str]:
    dates, years = dates_in(quote), years_in(quote)
    missing = []
    for entry in value.entries:
        day, month, year = entry.date.day, entry.date.month, entry.date.year
        if (day, month) not in dates:
            missing.append(text.day_of_year(entry.date))
        if value.year_stated and year not in years:
            missing.append(str(year))
    return list(dict.fromkeys(missing))
