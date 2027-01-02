"""Checks that the numbers and dates of a generated sentence are in its source.

The model writes German, English or Turkish and the source may be in another language,
so the sentence itself cannot be compared. Numbers, dates and language levels can. All
three languages are always accepted, so the check does not depend on the request.
"""

import re

from app.domain.evidence import MONTH_NAMES, dates_in, numbers_in, years_in
from app.domain.text import MONTHS

_DATE = re.compile(r"(?<![\d.,])(\d{1,2})\.(\d{1,2})\.(\d{4})?(?!\d)")
# "2027-07-15" and "15/07/2027". The US order 07/15/2027 is no date here and is refused.
_OTHER_DATE = re.compile(r"(?<!\d)(?:(\d{4})-(\d{2})-(\d{2})|(\d{1,2})/(\d{1,2})/(\d{4}))(?!\d)")
_MONTH_NUMBERS = {
    name: month
    for month, names in enumerate(MONTH_NAMES, start=1)
    for name in (*names, MONTHS[month - 1].lower())
}
_MONTH = "|".join(sorted(_MONTH_NUMBERS, key=len, reverse=True))
# A month next to a number: "15. Juli", "15th of July", "July 2027".
_DATED_MONTH = re.compile(
    rf"\d(?:\.|st|nd|rd|th)?\s*(?:of\s+)?\b({_MONTH})\b|\b({_MONTH})\b\.?\s+\d", re.IGNORECASE
)
_MAY_THE_VERB = re.compile(r"\bmay(?=\s+[a-z])")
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
    claim, source = (_MAY_THE_VERB.sub(" ", text.replace("İ", "i")) for text in (claim, source))
    words = set(re.findall(r"[^\W\d_]+", source.lower()))
    dates = [(int(day), int(month)) for day, month, _ in _DATE.findall(source)]
    numbers = numbers_in(_DATE.sub(" ", source))
    numbers |= {number for date in dates for number in date}
    numbers |= {int(year) for _, _, year in _DATE.findall(source) if year}
    numbers |= {_WORD_VALUES[word] for word in words & _WORD_VALUES.keys()}
    months = {_MONTH_NUMBERS[word] for word in words & _MONTH_NUMBERS.keys()}
    months |= {month for _, month in dates}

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
    for found in _OTHER_DATE.finditer(rest):
        year, month, day = found.group(1, 2, 3) if found[1] else found.group(6, 5, 4)
        if found[0] not in source and (
            (int(day), int(month)) not in source_dates or not has_number(year)
        ):
            missing.append(found[0])
    rest = _OTHER_DATE.sub(" ", rest)
    levels = set(_LEVEL.findall(source))
    missing += [level for level in _LEVEL.findall(rest) if level not in levels]
    rest = _LEVEL.sub(" ", rest)
    missing += [token for token in _NUMBER.findall(rest) if not has_number(token)]
    # Not "one", which is mostly an article or a pronoun, and not a Turkish suffix: "assist'ten".
    missing += [
        word
        for word in re.findall(r"(?<!\w['’])\b[^\W\d_]+", rest.lower())
        if _WORD_VALUES.get(word, 1) > 1 and _WORD_VALUES[word] not in numbers
    ]
    wrong_months = set()
    for names in _DATED_MONTH.findall(rest):
        name = "".join(names)
        month = _MONTH_NUMBERS[name.lower()]
        if month not in months:
            wrong_months.add(month)
            missing.append(name)
    # The dates in figures are checked above, and what is left like "6.5" is a grade or a score.
    rest = re.sub(r"(?<=\d)\.(?=\d)", ",", rest)
    for day, month in sorted(dates_in(rest) - source_dates):
        # Said once is enough: the day or the month alone may be missing already.
        if str(day) not in missing and month not in wrong_months:
            missing.append(f"{day} {MONTHS[month - 1]}")
    return list(dict.fromkeys(missing))
