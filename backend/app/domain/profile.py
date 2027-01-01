"""The part of the profile the rules need.

The browser keeps the full profile. Name, university, student number and research
topic are not part of these models, and unknown fields are refused.
"""

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.domain.grades import bavarian_grade
from app.domain.values import EnglishCertificate, GermanCertificate, Strict


class Grade(Strict):
    value: Decimal
    best: Decimal
    passing: Decimal

    @model_validator(mode="after")
    def _inside_scale(self):
        bavarian_grade(self.value, self.best, self.passing)  # raises ValueError
        return self

    def to_german(self) -> Decimal:
        return bavarian_grade(self.value, self.best, self.passing)


class _Common(Strict):
    german: GermanCertificate | None = None
    english: EnglishCertificate | None = None
    is_eu_citizen: bool | None = None
    # Euros per semester. None: the fee does not matter, 0: only free programs.
    max_tuition: Annotated[int, Field(ge=0, le=100000)] | None = None
    study_areas: list[str] = []
    grade: Grade | None = None


class BachelorProfile(_Common):
    degree_level: Literal["bachelor"]


class MasterProfile(_Common):
    degree_level: Literal["master"]
    total_ects: Annotated[int, Field(ge=0, le=600)] | None = None
    subject_ects: dict[str, Annotated[int, Field(ge=0, le=600)]] = {}
    degree_completed: bool | None = None
    current_ects: Annotated[int, Field(ge=0, le=600)] | None = None


class DoctorateProfile(_Common):
    degree_level: Literal["doctorate"]
    has_supervisor: bool | None = None


Profile = Annotated[
    BachelorProfile | MasterProfile | DoctorateProfile, Field(discriminator="degree_level")
]
