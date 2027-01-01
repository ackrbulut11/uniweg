"""Shapes of requirement values. Each field kind in config/degrees.yaml has one."""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- Language certificates. The same shapes describe what a program accepts
# (minimum scores) and what the applicant has (actual scores).

TdnScore = Annotated[int, Field(ge=0, le=5)]
CefrLevel = Literal["A1", "A2", "B1", "B2", "C1", "C2"]


class TestDaF(Strict):
    __test__ = False  # not a pytest class

    test: Literal["testdaf"] = "testdaf"
    reading: TdnScore
    listening: TdnScore
    writing: TdnScore
    speaking: TdnScore


class DSH(Strict):
    test: Literal["dsh"] = "dsh"
    level: Annotated[int, Field(ge=1, le=3)]


class Cefr(Strict):
    """A certificate that states a CEFR level, such as Goethe or telc."""

    test: Literal["cefr"] = "cefr"
    level: CefrLevel


class Ielts(Strict):
    test: Literal["ielts"] = "ielts"
    overall: Annotated[Decimal, Field(ge=0, le=9)]


class ToeflIbt120(Strict):
    """TOEFL iBT on the old 0-120 scale."""

    test: Literal["toefl_ibt_120"] = "toefl_ibt_120"
    total: Annotated[int, Field(ge=0, le=120)]


class ToeflIbt6(Strict):
    """TOEFL iBT on the new 1-6 scale. Never converted to or from 0-120."""

    test: Literal["toefl_ibt_6"] = "toefl_ibt_6"
    total: Annotated[Decimal, Field(ge=1, le=6)]


GermanCertificate = Annotated[TestDaF | DSH | Cefr, Field(discriminator="test")]
EnglishCertificate = Annotated[
    Ielts | ToeflIbt120 | ToeflIbt6 | Cefr, Field(discriminator="test")
]
Certificate = Annotated[
    TestDaF | DSH | Ielts | ToeflIbt120 | ToeflIbt6 | Cefr, Field(discriminator="test")
]


# --- Requirement values


class GradeValue(Strict):
    """max_grade is None when the source says there is no grade limit."""

    max_grade: Annotated[Decimal, Field(ge=1, le=4)] | None


class LanguageValue(Strict):
    """Any one of the accepted certificates is enough."""

    required: bool
    accepted: list[Certificate] = []

    @model_validator(mode="after")
    def _required_needs_options(self):
        if self.required and not self.accepted:
            raise ValueError("a required language needs at least one accepted certificate")
        return self


class EctsValue(Strict):
    min_ects: Annotated[int, Field(gt=0)]


class SubjectArea(Strict):
    area: str
    min_ects: Annotated[int, Field(gt=0)]


class SubjectEctsValue(Strict):
    """An empty list means the source says there is no minimum per subject."""

    areas: list[SubjectArea]


class TuitionValue(Strict):
    """Tuition for non-EU students, without the semester contribution."""

    charged: bool
    eur_per_semester: Annotated[Decimal, Field(gt=0)] | None = None


class DateEntry(Strict):
    audience: Literal["all", "eu", "non_eu"]
    date: date


class DateValue(Strict):
    """A fixed date belongs to one intake. 'rolling' means no fixed date.

    year_stated is False when the source repeats the date every year without naming
    the year, as in "bis 15. Juli"."""

    type: Literal["fixed", "rolling"]
    intake: str | None = None
    entries: list[DateEntry] = []
    year_stated: bool = True

    @model_validator(mode="after")
    def _fixed_needs_dates(self):
        if self.type == "fixed" and not (self.intake and self.entries):
            raise ValueError("a fixed date needs an intake and at least one entry")
        if self.type == "rolling" and self.entries:
            raise ValueError("a rolling date has no entries")
        audiences = [entry.audience for entry in self.entries]
        if len(set(audiences)) != len(audiences) or ("all" in audiences and len(audiences) > 1):
            raise ValueError("date audiences overlap")
        return self


class UniAssistValue(Strict):
    uni_assist: bool
    vpd: bool


class EarlyApplicationValue(Strict):
    """Whether one may apply before the previous degree is finished."""

    allowed: bool
    min_ects: Annotated[int, Field(gt=0)] | None = None


class AvailabilityValue(Strict):
    """open is False when the program no longer admits students."""

    open: bool


class TextValue(Strict):
    """For fields without a rule yet. Always shown as unclear."""

    text: str


VALUE_MODELS: dict[str, type[Strict]] = {
    "grade": GradeValue,
    "language": LanguageValue,
    "ects": EctsValue,
    "subject_ects": SubjectEctsValue,
    "tuition": TuitionValue,
    "start_date": DateValue,
    "deadline": DateValue,
    "uni_assist": UniAssistValue,
    "early_application": EarlyApplicationValue,
    "availability": AvailabilityValue,
    "text": TextValue,
}


def parse_value(kind: str, raw: dict) -> Strict:
    return VALUE_MODELS[kind].model_validate(raw)
