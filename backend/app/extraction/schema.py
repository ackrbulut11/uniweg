"""The fixed JSON schema the model has to fill, and its way to a requirement value.

The schema is flatter than app/domain/values.py, because models fill simple shapes
more reliably. Everything that needs a decision (which intake, which year, what to do
with a gap) happens in to_value, not in the model.
"""

from dataclasses import dataclass
from decimal import Decimal
from functools import cache
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, create_model

from app.catalog import load_catalog
from app.domain.intakes import Season, resolve
from app.domain.values import CefrLevel


class Answer(BaseModel):
    found: bool = Field(description="Kaynaklarda bu şart hakkında bir ifade var mı?")
    source: int | None = Field(None, description="Alıntının geldiği <source> numarası")
    quote: str | None = Field(
        None, description="Kaynaktan harfi harfine, tek ve kesintisiz parça"
    )
    ambiguous: bool = Field(
        False, description="İfade yoruma açık, koşullu ya da kaynaklar çelişiyor"
    )
    note: str | None = Field(None, description="Gerekiyorsa Türkçe kısa açıklama")


class GradeAnswer(Answer):
    no_limit: bool = Field(False, description="Kaynak not sınırı olmadığını açıkça yazıyor")
    max_grade: float | None = Field(
        None, description="Alman sisteminde kabul edilen en kötü not, örneğin 2.5"
    )


class CertificateAnswer(BaseModel):
    test: Literal["testdaf", "dsh", "cefr", "ielts", "toefl_ibt_120", "toefl_ibt_6"] = Field(
        description="cefr: yalnızca A1-C2 seviyesi isteniyor. toefl_ibt_6: 1-6 ölçeği"
    )
    score: float | None = Field(None, description="En düşük puan; DSH-2 için 2, TDN 4 için 4")
    cefr_level: CefrLevel | None = None
    testdaf_sections: list[int] | None = Field(
        None, description="Bölümler farklıysa: okuma, dinleme, yazma, konuşma"
    )


class LanguageAnswer(Answer):
    required: bool | None = Field(None, description="Bu dil için belge gerekiyor mu?")
    certificates: list[CertificateAnswer] = Field(
        default=[], description="Alıntıda geçen belgeler; herhangi biri yeterli"
    )
    alternative_to: Literal["english", "german"] | None = Field(
        None, description="Kaynak 'İngilizce VEYA Almanca' diyorsa öteki dil"
    )


class EctsAnswer(Answer):
    min_ects: int | None = None


class TuitionAnswer(Answer):
    charged: bool | None = Field(
        None, description="Öğrenim ücreti var mı? Dönem katkı payı (Semesterbeitrag) sayılmaz"
    )
    eur_per_semester: float | None = None


class DateAnswer(BaseModel):
    audience: Literal["all", "eu", "non_eu"]
    day: int | None
    month: int
    year: int | None = Field(description="Kaynakta yazmıyorsa null")
    season: Season | None = Field(
        description="Tarihin ait olduğu dönem: winter (Ekim) veya summer (Nisan)"
    )


class DatesAnswer(Answer):
    rolling: bool = Field(False, description="Sabit tarih yok, sürekli başvuru")
    dates: list[DateAnswer] = Field(default=[], description="Kaynaktaki bütün dönemler")


class UniAssistAnswer(Answer):
    uni_assist: bool | None = Field(None, description="Başvuru uni-assist üzerinden mi?")
    vpd: bool | None = Field(None, description="uni-assist ön belgesi (VPD) gerekli mi?")


class EarlyApplicationAnswer(Answer):
    allowed: bool | None = None
    min_ects: int | None = Field(None, description="Yalnızca kaynakta sayı olarak yazıyorsa")


class AvailabilityAnswer(Answer):
    open: bool | None = None


class TextAnswer(Answer):
    text: str | None = Field(None, description="Şartın Türkçe, tek cümlelik özeti")


@cache
def _subject_ects_answer() -> type[Answer]:
    areas = tuple(load_catalog().subject_areas)
    area = create_model("AreaAnswer", area=(Literal[areas], ...), min_ects=(int, ...))
    return create_model(
        "SubjectEctsAnswer",
        __base__=Answer,
        no_minimum=(bool, Field(False, description="Kaynak alt sınır olmadığını yazıyor")),
        areas=(list[area], Field(default=[])),
        other_areas=(
            str | None,
            Field(None, description="Listedeki alanlara uymayan şartlar, AKTS sayılarıyla"),
        ),
    )


def _answer_model(kind: str) -> type[Answer]:
    if kind == "subject_ects":
        return _subject_ects_answer()
    return {
        "grade": GradeAnswer,
        "language": LanguageAnswer,
        "ects": EctsAnswer,
        "tuition": TuitionAnswer,
        "start_date": DatesAnswer,
        "deadline": DatesAnswer,
        "uni_assist": UniAssistAnswer,
        "early_application": EarlyApplicationAnswer,
        "availability": AvailabilityAnswer,
        "text": TextAnswer,
    }[kind]


def _require_every_field(schema: dict) -> None:
    schema["required"] = list(schema["properties"])


@cache
def build_schema(degree_level: str) -> type[BaseModel]:
    """The model is told to answer every field. If it still leaves one out, that field is
    None here and the other answers stay usable."""
    fields = load_catalog().degrees[degree_level].fields
    return create_model(
        "Requirements",
        __config__=ConfigDict(json_schema_extra=_require_every_field),
        **{
            spec.key: (_answer_model(spec.kind) | None, Field(None, description=spec.label))
            for spec in fields
        },
    )


# --- From the answer to a value


class Gap(ValueError):
    """The source states something, but not enough for a value."""


@dataclass(frozen=True)
class Converted:
    value: dict | None
    ambiguous: bool
    note: str | None


def to_value(kind: str, answer: Answer, target_intake: str) -> Converted:
    """Raises ValueError when the model says "found" but gives no usable value."""
    note, ambiguous = answer.note, answer.ambiguous
    try:
        value = _CONVERTERS[kind](answer, target_intake)
    except Gap as gap:
        return Converted(None, True, _join(str(gap), note))
    except ValueError:
        if not ambiguous:
            raise
        value = None
    if getattr(answer, "other_areas", None):
        ambiguous = True
        note = _join(f"Listede olmayan alanlar: {answer.other_areas}.", note)
    return Converted(value, ambiguous, note)


def _join(*parts: str | None) -> str:
    return " ".join(part for part in parts if part)


def _needed(value):
    if value is None:
        raise ValueError("değer boş")
    return value


def _decimal(value: float | None) -> str:
    return str(Decimal(str(_needed(value))))


def _whole(value: float | None) -> int:
    if _needed(value) != int(value):
        raise ValueError(f"{value} tam sayı değil")
    return int(value)


def _grade(answer, _target):
    return {"max_grade": None if answer.no_limit else _decimal(answer.max_grade)}


def _certificate(cert: CertificateAnswer) -> dict:
    match cert.test:
        case "cefr":
            return {"test": "cefr", "level": _needed(cert.cefr_level)}
        case "dsh":
            return {"test": "dsh", "level": _whole(cert.score)}
        case "ielts":
            return {"test": "ielts", "overall": _decimal(cert.score)}
        case "toefl_ibt_120":
            return {"test": cert.test, "total": _whole(cert.score)}
        case "toefl_ibt_6":
            return {"test": cert.test, "total": _decimal(cert.score)}
        case "testdaf":
            scores = cert.testdaf_sections or [_whole(cert.score)] * 4
            sections = ("reading", "listening", "writing", "speaking")
            return {"test": "testdaf"} | dict(zip(sections, scores, strict=True))


def _language(answer, _target):
    if not _needed(answer.required):
        return {"required": False}
    return {"required": True, "accepted": [_certificate(c) for c in answer.certificates]}


def _ects(answer, _target):
    return {"min_ects": _needed(answer.min_ects)}


def _subject_ects(answer, _target):
    areas = [area.model_dump() for area in answer.areas]
    if not areas and not answer.no_minimum:
        raise Gap("Alan şartı tek tek alanlara ayrılamadı.")
    if len({area["area"] for area in areas}) != len(areas):
        raise Gap("Aynı alan birden fazla kez geçiyor.")
    return {"areas": areas}


def _tuition(answer, _target):
    if not _needed(answer.charged):
        return {"charged": False}
    amount = answer.eur_per_semester
    return {"charged": True, "eur_per_semester": None if amount is None else _decimal(amount)}


def _dates(answer, target):
    if answer.rolling:
        return {"type": "rolling"}
    if not answer.dates:
        raise ValueError("tarih boş")
    by_intake: dict[str, list] = {}
    for entry in answer.dates:
        if entry.day is None:
            raise Gap("Kaynak gün yazmıyor, yalnızca ayı yazıyor.")
        if entry.season is None:
            raise Gap("Tarihin hangi dönem için olduğu belli değil.")
        day, intake = resolve(entry.day, entry.month, entry.year, entry.season, target)
        by_intake.setdefault(intake, []).append((entry, day))
    intake = target if target in by_intake else max(by_intake)
    chosen = by_intake[intake]
    return {
        "type": "fixed",
        "intake": intake,
        "entries": [{"audience": e.audience, "date": day.isoformat()} for e, day in chosen],
        "year_stated": all(entry.year is not None for entry, _ in chosen),
    }


def _uni_assist(answer, _target):
    return {"uni_assist": _needed(answer.uni_assist), "vpd": _needed(answer.vpd)}


def _early_application(answer, _target):
    allowed = _needed(answer.allowed)
    return {"allowed": allowed, "min_ects": answer.min_ects if allowed else None}


def _availability(answer, _target):
    return {"open": _needed(answer.open)}


def _text(answer, _target):
    return {"text": _needed(answer.text)}


_CONVERTERS = {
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
