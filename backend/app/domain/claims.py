"""Checks that the numbers and dates of a generated sentence are in its source.

The model writes Turkish and the source is German or English, so the sentence itself
cannot be compared. Numbers, dates and language levels can.
"""

import re

from app.domain.evidence import MONTH_NAMES, dates_in, numbers_in, years_in
from app.domain.text import MONTHS

_DATE = re.compile(r"(?<![\d.,])(\d{1,2})\.(\d{1,2})\.(\d{4})?(?!\d)")
_LEVEL = re.compile(r"\b[ABC][12]\b")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
# Pages write small numbers as words: "vier Semester", "two letters".
_WORDS = {
    1: "ein eine einen einem einer eins one",
    2: "zwei two",
    3: "drei three",
    4: "vier four",
    5: "fünf five",
    6: "sechs six",
    7: "sieben seven",
    8: "acht eight",
    9: "neun nine",
    10: "zehn ten",
    11: "elf eleven",
    12: "zwölf twelve",
}
_WORD_VALUES = {word: number for number, words in _WORDS.items() for word in words.split()}


def unsupported(claim: str, source: str) -> list[str]:
    """Numbers, dates and levels of the claim that the source does not contain."""
    words = set(re.findall(r"[^\W\d_]+", source.lower()))
    dates = [(int(day), int(month)) for day, month, _ in _DATE.findall(source)]
    numbers = numbers_in(_DATE.sub(" ", source))
    numbers |= {number for date in dates for number in date}
    numbers |= {int(year) for _, _, year in _DATE.findall(source) if year}
    numbers |= {_WORD_VALUES[word] for word in words & _WORD_VALUES.keys()}

    def has_month(month: int) -> bool:
        names = {*MONTH_NAMES[month - 1], MONTHS[month - 1].lower()}
        return bool(words & names) or any(month == m for _, m in dates)

    def has_number(token: str) -> bool:
        # 2027 is also in "2026/27".
        return bool(numbers_in(token) & (numbers | years_in(source)))

    source_dates = dates_in(source)
    missing = []
    for found in _DATE.finditer(claim):
        day, month, year = int(found[1]), int(found[2]), found[3]
        if (day, month) not in source_dates or (year and not has_number(year)):
            missing.append(found[0])
    rest = _DATE.sub(" ", claim)
    levels = set(_LEVEL.findall(source))
    missing += [level for level in _LEVEL.findall(rest) if level not in levels]
    rest = _LEVEL.sub(" ", rest)
    missing += [token for token in _NUMBER.findall(rest) if not has_number(token)]
    for month, name in enumerate(MONTHS, start=1):
        if re.search(rf"\d\s+{name}\b|\b{name}\s+\d", rest) and not has_month(month):
            missing.append(name)
    for day, month in sorted(dates_in(rest) - source_dates):
        date = f"{day} {MONTHS[month - 1]}"
        # Said once is enough: the day or the month alone may be missing already.
        if not {str(day), MONTHS[month - 1]} & set(missing):
            missing.append(date)
    return list(dict.fromkeys(missing))
