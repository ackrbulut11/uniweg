"""Decides one requirement for one profile. Plain Python, no LLM, no framework."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from app.domain import text
from app.domain.grades import GradeCheck, check_max_grade
from app.domain.values import DateValue
from app.language import t


class Status(StrEnum):
    MET = "met"
    UNCLEAR = "unclear"
    MISSING = "missing"
    ELIMINATED = "eliminated"


# Worst last. The order also decides how results are grouped.
SEVERITY = {
    Status.MET: 0,
    Status.UNCLEAR: 1,
    Status.MISSING: 2,
    Status.ELIMINATED: 3,
}


class Quote(BaseModel):
    quote: str
    url: str


class Evidence(Quote):
    checked_at: date
    more: list[Quote] = []  # a few values need a second sentence


class Requirement(BaseModel):
    """value is None when the source does not state one.

    'absent' marks a field nobody has extracted yet, which is not the same as
    the source being silent about it.
    """

    model_config = ConfigDict(frozen=True)

    field: str
    label: str
    kind: str
    value: Any = None
    review_status: Literal["absent", "pending", "approved", "rejected"]
    ambiguous: bool = False
    note: str | None = None
    alternative_group: str | None = None
    evidence: Evidence | None = None


@dataclass(frozen=True)
class Outcome:
    status: Status
    reason: str


@dataclass(frozen=True)
class Context:
    today: date
    intake: str


def _met(reason: str) -> Outcome:
    return Outcome(Status.MET, reason)


def _unclear(reason: str) -> Outcome:
    return Outcome(Status.UNCLEAR, reason)


def _missing(reason: str) -> Outcome:
    return Outcome(Status.MISSING, reason)


def _eliminated(reason: str) -> Outcome:
    return Outcome(Status.ELIMINATED, reason)


def rounded_grade(grade: Decimal) -> Decimal:
    return grade.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _grade(value, profile, _ctx) -> Outcome:
    if value.max_grade is None:
        return _met(t("Not sınırı yok."))
    if profile.grade is None:
        return _unclear(t("Profilinde not ortalaması yok."))
    german = profile.grade.to_german()
    shown = {"grade": text.number(rounded_grade(german)), "limit": text.number(value.max_grade)}
    match check_max_grade(german, value.max_grade):
        case GradeCheck.MET:
            return _met(t("Tahmini Alman notun {grade}, sınır {limit}.", **shown))
        case GradeCheck.DEPENDS_ON_ROUNDING:
            return _unclear(
                t(
                    "Tahmini Alman notun {grade}, sınır {limit}; "
                    "sonuç üniversitenin yuvarlamasına bağlı.",
                    **shown,
                )
            )
        case GradeCheck.NOT_MET:
            return _missing(t("Tahmini Alman notun {grade}, sınır {limit}.", **shown))


_CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"]


def _covers(own, needed) -> bool:
    """Both certificates are of the same test."""
    match needed.test:
        case "testdaf":
            return all(
                getattr(own, section) >= getattr(needed, section)
                for section in ("reading", "listening", "writing", "speaking")
            )
        case "cefr":
            return _CEFR_ORDER.index(own.level) >= _CEFR_ORDER.index(needed.level)
        case "dsh":
            return own.level >= needed.level
        case "ielts":
            return own.overall >= needed.overall
        case "toefl_ibt_120" | "toefl_ibt_6":
            return own.total >= needed.total
    raise ValueError(f"unknown test {needed.test!r}")


def _language(value, own) -> Outcome:
    if not value.required:
        return _met(t("Bu dil için belge istenmiyor."))
    needed = text.describe("language", value)
    if own is None:
        return _missing(t("Belgen yok; istenen: {needed}.", needed=needed))
    comparable = [cert for cert in value.accepted if cert.test == own.test]
    mine = text.certificate(own)
    if not comparable:
        return _unclear(
            t(
                "{mine} kaynakta geçmiyor ve resmi denkliği kayıtlı değil; istenen: {needed}.",
                mine=mine,
                needed=needed,
            )
        )
    if any(_covers(own, cert) for cert in comparable):
        return _met(t("{mine} yeterli.", mine=mine))
    return _missing(t("{mine} yetmiyor; istenen: {needed}.", mine=mine, needed=needed))


def _ects(value, profile, _ctx) -> Outcome:
    own = getattr(profile, "total_ects", None)
    if own is None:
        return _unclear(t("Profilinde toplam AKTS yok."))
    reason = t("{own} AKTS'n var, en az {needed} isteniyor.", own=own, needed=value.min_ects)
    return _met(reason) if own >= value.min_ects else _missing(reason)


def _subject_ects(value, profile, _ctx) -> Outcome:
    if not value.areas:
        return _met(t("Alan bazlı alt sınır yok."))
    own = getattr(profile, "subject_ects", {})
    short = [a for a in value.areas if a.area in own and own[a.area] < a.min_ects]
    if short:
        parts = [f"{text.subject_area(a.area)} {own[a.area]}/{a.min_ects}" for a in short]
        return _missing(t("Alan AKTS'si yetmiyor: {areas}.", areas=", ".join(parts)))
    unknown = [text.subject_area(a.area) for a in value.areas if a.area not in own]
    if unknown:
        return _unclear(t("Profilinde şu alanların AKTS'si yok: {areas}.", areas=", ".join(unknown)))
    return _met(t("Alan AKTS'lerinin hepsi yeterli."))


def _tuition(value, profile, _ctx) -> Outcome:
    if not value.charged:
        return _met(t("AB dışı öğrenciden ücret alınmıyor."))
    if profile.is_eu_citizen:
        return _met(t("Ücret yalnızca AB dışı öğrenciler için."))
    amount = text.describe("tuition", value)
    fee, limit = value.eur_per_semester, profile.max_tuition
    if limit is None or (fee is not None and fee <= limit):
        return _met(t("AB dışı öğrenciye ücretli: {amount}.", amount=amount))
    if profile.is_eu_citizen is None:
        return _unclear(t("AB dışı öğrenciye ücretli; profilinde vatandaşlık bilgisi yok."))
    if limit == 0:
        return _eliminated(
            t("AB dışı öğrenciye ücretli ({amount}), sen yalnızca ücretsiz istedin.", amount=amount)
        )
    shown = text.euros(limit)
    if fee is None:
        return _unclear(
            t("AB dışı öğrenciye ücretli. Kaynakta tutar yazmıyor, sınırın {limit}.", limit=shown)
        )
    return _eliminated(
        t("AB dışı öğrenciye ücretli ({amount}), sınırın {limit}.", amount=amount, limit=shown)
    )


def applicable_dates(value: DateValue, is_eu_citizen: bool | None) -> set[date]:
    """Dates that may apply to this applicant. More than one means it is unknown."""
    audience = {True: "eu", False: "non_eu", None: None}[is_eu_citizen]
    return {
        entry.date
        for entry in value.entries
        if entry.audience == "all" or audience is None or entry.audience == audience
    }


def _dated(value: DateValue, profile, ctx: Context, decide: Callable[[date], Outcome]) -> Outcome:
    if value.type == "rolling":
        return _met(t("Sürekli başvuru alıyor."))
    if value.intake != ctx.intake:
        return _unclear(
            t(
                "Tarih {stated} için; {wanted} tarihi henüz belli değil, bu yüzden tahmini.",
                stated=text.intake(value.intake),
                wanted=text.intake(ctx.intake),
            )
        )
    if profile.is_eu_citizen is None and any(e.audience != "all" for e in value.entries):
        return _unclear(t("Tarih vatandaşlığa göre değişiyor; profilinde vatandaşlık bilgisi yok."))
    dates = applicable_dates(value, profile.is_eu_citizen)
    if len(dates) != 1:
        return _unclear(t("Kaynakta senin başvuru grubun için tarih yok."))
    return decide(dates.pop())


def _deadline(value, profile, ctx) -> Outcome:
    def decide(last_day: date) -> Outcome:
        day = text.day(last_day) + text.year_note(value)
        if last_day < ctx.today:
            return _eliminated(t("Son başvuru tarihi geçti: {day}.", day=day))
        return _met(t("Son başvuru {day}.", day=day))

    return _dated(value, profile, ctx, decide)


def _start_date(value, profile, ctx) -> Outcome:
    def decide(first_day: date) -> Outcome:
        if first_day > ctx.today:
            return _met(t("Başvuru {day} tarihinde açılıyor.", day=text.day(first_day)))
        return _met(t("Başvuru {day} tarihinde açıldı.", day=text.day(first_day)))

    return _dated(value, profile, ctx, decide)


def _uni_assist(value, _profile, _ctx) -> Outcome:
    return _met(t("Başvuru yolu: {route}.", route=text.describe("uni_assist", value)))


def _early_application(value, profile, _ctx) -> Outcome:
    completed = getattr(profile, "degree_completed", None)
    if completed:
        return _met(t("Diploman var."))
    if not value.allowed:
        if completed is None:
            return _unclear(t("Başvuruda diploma isteniyor; profilinde mezuniyet bilgisi yok."))
        return _missing(t("Başvuruda diploma isteniyor, henüz mezun değilsin."))
    if value.min_ects is None:
        return _met(t("Diploma çıkmadan başvurabilirsin."))
    own = getattr(profile, "current_ects", None)
    if own is None:
        return _unclear(
            t(
                "Diploma çıkmadan en az {needed} AKTS isteniyor; profilinde şu anki AKTS yok.",
                needed=value.min_ects,
            )
        )
    reason = t(
        "Diploma çıkmadan en az {needed} AKTS isteniyor, şu an {own} AKTS'n var.",
        needed=value.min_ects,
        own=own,
    )
    return _met(reason) if own >= value.min_ects else _missing(reason)


def _availability(value, _profile, _ctx) -> Outcome:
    if value.open:
        return _met(t("Program başvuruya açık."))
    return _eliminated(t("Program kapandı."))


def _text(_value, _profile, _ctx) -> Outcome:
    return _unclear(t("Bu şart otomatik karşılaştırılmıyor, kaynağı kendin kontrol et."))


_RULES = {
    "grade": _grade,
    "ects": _ects,
    "subject_ects": _subject_ects,
    "tuition": _tuition,
    "start_date": _start_date,
    "deadline": _deadline,
    "uni_assist": _uni_assist,
    "early_application": _early_application,
    "availability": _availability,
    "text": _text,
}


def evaluate(req: Requirement, profile, today: date, intake: str) -> Outcome:
    # These checks come first, so an unapproved value can never decide anything.
    if req.review_status == "absent":
        return _unclear(t("Bu şart henüz girilmedi."))
    if req.review_status == "rejected":
        return _unclear(t("Çıkarılan değer reddedildi, doğru değer henüz girilmedi."))
    if req.review_status == "pending":
        return _unclear(t("Değer onaylanmadığı için hesaba katılmadı."))
    if req.ambiguous:
        return _unclear(t(req.note) if req.note else t("Kaynaktaki ifade yoruma açık."))
    if req.value is None:
        return _unclear(t("Kaynak bu şart hakkında bir şey yazmıyor."))
    if req.kind == "language":
        return _language(req.value, getattr(profile, req.field))
    return _RULES[req.kind](req.value, profile, Context(today, intake))
