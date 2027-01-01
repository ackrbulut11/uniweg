"""Small builders so each test states only what it is about."""

from datetime import date

from pydantic import TypeAdapter

from app.domain.profile import Profile
from app.domain.ranking import Program
from app.domain.rules import Requirement
from app.domain.values import parse_value

TODAY = date(2027, 1, 15)
INTAKE = "2027-winter"

TAU_GRADE = {"value": "3.05", "best": "4", "passing": "2"}


def requirement(field="total_ects", kind="ects", value=None, **overrides):
    data = {
        "field": field,
        "label": field,
        "kind": kind,
        "value": None if value is None else parse_value(kind, value),
        "review_status": "approved",
    }
    return Requirement(**(data | overrides))


def program(*requirements, program_id="p", **overrides):
    data = {
        "program_id": program_id,
        "university": "U",
        "program": "P",
        "degree_level": "master",
        "departments": ["computer_engineering"],
        "is_example": True,
        "requirements": list(requirements),
    }
    return Program(**(data | overrides))


def master(**fields):
    return TypeAdapter(Profile).validate_python({"degree_level": "master"} | fields)


def deadline(day, intake=INTAKE, audience="all", year_stated=True, **overrides):
    value = {
        "type": "fixed",
        "intake": intake,
        "entries": [{"audience": audience, "date": day}],
        "year_stated": year_stated,
    }
    return requirement("application_deadline", "deadline", value, **overrides)


def language(field, *accepted, **overrides):
    return requirement(field, "language", {"required": True, "accepted": list(accepted)}, **overrides)


def testdaf(reading, listening, writing, speaking):
    return {
        "test": "testdaf",
        "reading": reading,
        "listening": listening,
        "writing": writing,
        "speaking": speaking,
    }


testdaf.__test__ = False
