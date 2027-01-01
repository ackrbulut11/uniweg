"""Checks that a quote contains the numbers and dates of the value taken from it.

quotes.py makes sure the quote is real. This makes sure it also says what is claimed.
"""

import re
from decimal import Decimal

from app.domain import text
from app.domain.values import DateValue, TextValue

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


def missing_from_quote(value, quote: str) -> list[str]:
    """The parts of the value that the quote does not contain. Empty means it fits."""
    if isinstance(value, DateValue):
        return _missing_dates(value, quote)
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
    """Every reading of the numbers in a text: 4.000 is four, and four thousand."""
    found = set()
    for token in re.findall(_NUMBER, quote):
        parts = re.split(r"[.,]", token)
        if len(parts) <= 2:
            found.add(Decimal(".".join(parts)))
        if len(parts) > 1 and all(len(part) == 3 for part in parts[1:]):
            found.add(Decimal("".join(parts)))  # 4.000 and 4,000 are four thousand
    return found


def _missing_dates(value: DateValue, quote: str) -> list[str]:
    numbers = {int(n) for n in re.findall(r"\d+", quote)}
    words = set(re.findall(r"[^\W\d_]+", quote.lower()))
    names_a_month = any(words.intersection(names) for names in MONTH_NAMES)
    missing = []
    for entry in value.entries:
        day, month, year = entry.date.day, entry.date.month, entry.date.year
        if day not in numbers:
            missing.append(str(day))
        in_words = bool(words.intersection(MONTH_NAMES[month - 1]))
        # A table row may write one date as "23.1." and the next as "31 Aug".
        in_figures = re.search(rf"(?<!\d)0?{day}\.\s?0?{month}(?!\d)", quote)
        if not (in_figures or (in_words if names_a_month else month in numbers)):
            missing.append(text.MONTHS[month - 1])
        if value.year_stated and not {year, year % 100} & numbers:
            missing.append(str(year))
    return list(dict.fromkeys(missing))
