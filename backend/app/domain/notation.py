"""Short text a person can type -> requirement value.

Used for the answer key and for corrections on the review page. Text that does not
fit exactly is an error; nothing is guessed.
"""

import re
from typing import Literal, NamedTuple

from pydantic import ValidationError

from app.catalog import load_catalog
from app.domain.intakes import resolve
from app.domain.values import Strict, parse_value
from app.language import t

HINTS = {
    "grade": "2,5 | sınır yok",
    "language": "B2; IELTS 6,5; TOEFL 80; DSH-2; TestDaF 4 4 4 4 | gerekmiyor",
    "ects": "180",
    "subject_ects": "Matematik 30; Bilgisayar bilimi 60 | yok",
    "tuition": "ücretsiz | 1500 (dönem başına €) | ücretli",
    "start_date": "01.04.2027 | AB 01.06.2027; AB dışı 01.04.2027 | sürekli",
    "deadline": "15.07.2027 | AB 15.07.2027; AB dışı 31.05.2027 | sürekli",
    "uni_assist": "uni-assist | VPD | uni-assist; VPD | doğrudan",
    "early_application": "evet | evet 140 (en az AKTS) | hayır",
    "availability": "açık | kapandı",
    "text": "kısa açıklama",
}


class NotationError(ValueError):
    pass


class Reading(NamedTuple):
    state: Literal["value", "absent", "ambiguous"]
    value: Strict | None = None


def plain(text: str) -> str:
    """Lower case, without the Turkish difference between ı and i."""
    return re.sub(r"\s+", " ", text.replace("İ", "i").lower().replace("ı", "i")).strip()


def parse(kind: str, text: str, target_intake: str) -> Strict:
    try:
        raw = _PARSERS[kind](text.strip(), target_intake)
        return parse_value(kind, raw)
    except (ValueError, ValidationError) as error:
        message = t("“{typed}” anlaşılmadı. Örnek: {example}", typed=text, example=HINTS[kind])
        raise NotationError(message) from error


def read(kind: str, text: str, target_intake: str) -> Reading:
    """Like parse, but also understands that there is no value to write down."""
    match plain(text):
        case "kaynakta yok":
            return Reading("absent")
        case "yoruma açik":
            return Reading("ambiguous")
    return Reading("value", parse(kind, text, target_intake))


def _parts(text: str) -> list[str]:
    return [part.strip() for part in text.split(";") if part.strip()]


def _match(pattern: str, text: str) -> re.Match:
    match = re.fullmatch(pattern, plain(text))
    if not match:
        raise ValueError(text)
    return match


def _choice(text: str, choices: dict[str, dict]) -> dict | None:
    return {plain(key): value for key, value in choices.items()}.get(plain(text))


def _decimal(text: str) -> str:
    return _match(r"\d+([.,]\d+)?", text)[0].replace(",", ".")


def _grade(text, _target):
    return _choice(text, {"sınır yok": {"max_grade": None}}) or {"max_grade": _decimal(text)}


def _certificate(text: str) -> dict:
    words = plain(text).replace("-", " ").split()
    match words:
        case [level] if re.fullmatch(r"[abc][12]", level):
            return {"test": "cefr", "level": level.upper()}
        case ["dsh", level]:
            return {"test": "dsh", "level": int(level)}
        case ["ielts", score]:
            return {"test": "ielts", "overall": _decimal(score)}
        case ["toefl", score]:
            number = _decimal(score)
            # The two scales do not overlap in practice: 1-6 and 0-120.
            if float(number) <= 6:
                return {"test": "toefl_ibt_6", "total": number}
            return {"test": "toefl_ibt_120", "total": int(number)}
        case ["testdaf", *scores] if len(scores) in (1, 4):
            numbers = [int(score) for score in scores] * (4 // len(scores))
            sections = ("reading", "listening", "writing", "speaking")
            return {"test": "testdaf"} | dict(zip(sections, numbers, strict=True))
    raise ValueError(text)


def _language(text, _target):
    return _choice(text, {"gerekmiyor": {"required": False}}) or {
        "required": True,
        "accepted": [_certificate(part) for part in _parts(text)],
    }


def _ects(text, _target):
    return {"min_ects": int(_match(r"\d+", text)[0])}


def _subject_ects(text, _target):
    if plain(text) == "yok":
        return {"areas": []}
    keys = {}
    for key, label in load_catalog().subject_areas.items():
        keys |= {plain(key): key, plain(label): key}
    areas = []
    for part in _parts(text):
        name, number = _match(r"(.+) (\d+)", part).groups()
        if name not in keys:
            raise ValueError(part)
        areas.append({"area": keys[name], "min_ects": int(number)})
    if not areas:
        raise ValueError(text)
    return {"areas": areas}


def _tuition(text, _target):
    fixed = _choice(text, {"ücretsiz": {"charged": False}, "ücretli": {"charged": True}})
    if re.fullmatch(r"\d{1,3}[.,]\d{3}", plain(text)):  # 1.500 is how Turkish writes 1500
        text = re.sub(r"[.,]", "", text)
    return fixed or {"charged": True, "eur_per_semester": _decimal(text)}


def _dates(text, target):
    if plain(text) == "sürekli":
        return {"type": "rolling"}
    audiences = {None: "all", "ab": "eu", "ab dişi": "non_eu"}
    entries, intakes, years_stated = [], set(), set()
    for part in _parts(text):
        found = _match(
            r"(?:(yaz|kiş) )?(?:(ab dişi|ab) )?(\d{1,2})\.(\d{1,2})\.(\d{4})?", part
        )
        season = {"yaz": "summer", "kiş": "winter", None: target.split("-")[1]}[found[1]]
        year = int(found[5]) if found[5] else None
        day, intake = resolve(int(found[3]), int(found[4]), year, season, target)
        entries.append({"audience": audiences[found[2]], "date": day})
        intakes.add(intake)
        years_stated.add(year is not None)
    if len(intakes) != 1:
        raise ValueError("dates of one intake only")
    return {
        "type": "fixed",
        "intake": intakes.pop(),
        "entries": entries,
        "year_stated": False not in years_stated,
    }


def _uni_assist(text, _target):
    chosen = {plain(part) for part in _parts(text)}
    if chosen == {plain("doğrudan")}:
        return {"uni_assist": False, "vpd": False}
    if not chosen or not chosen <= {"uni-assist", "vpd"}:
        raise ValueError(text)
    return {"uni_assist": "uni-assist" in chosen, "vpd": "vpd" in chosen}


def _early_application(text, _target):
    found = _match(rf"({plain('hayır')}|evet)(?: (\d+))?", text)
    if found[1] != "evet":
        return {"allowed": False}
    return {"allowed": True, "min_ects": int(found[2]) if found[2] else None}


def _availability(text, _target):
    value = _choice(text, {"açık": {"open": True}, "kapandı": {"open": False}})
    if value is None:
        raise ValueError(text)
    return value


def _text(text, _target):
    if not text:
        raise ValueError("empty")
    return {"text": text}


_PARSERS = {
    "grade": _grade,
    "language": _language,
    "ects": _ects,
    "subject_ects": _subject_ects,
    "tuition": _tuition,
    "start_date": _dates,
    "deadline": _dates,
    "uni_assist": _uni_assist,
    "early_application": _early_application,
    "availability": _availability,
    "text": _text,
}
