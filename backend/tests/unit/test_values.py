import pytest
from pydantic import TypeAdapter, ValidationError

from app.domain.profile import Profile
from app.domain.values import parse_value


def test_required_language_without_options_is_invalid():
    with pytest.raises(ValidationError):
        parse_value("language", {"required": True, "accepted": []})


def test_fixed_date_must_name_its_intake():
    with pytest.raises(ValidationError):
        parse_value(
            "deadline", {"type": "fixed", "entries": [{"audience": "all", "date": "2027-07-15"}]}
        )


def test_overlapping_audiences_are_invalid():
    entries = [
        {"audience": "all", "date": "2027-07-15"},
        {"audience": "non_eu", "date": "2027-05-15"},
    ]
    with pytest.raises(ValidationError):
        parse_value("deadline", {"type": "fixed", "intake": "2027-winter", "entries": entries})


def test_old_toefl_score_does_not_fit_the_new_scale():
    with pytest.raises(ValidationError):
        parse_value(
            "language", {"required": True, "accepted": [{"test": "toefl_ibt_6", "total": 80}]}
        )


@pytest.mark.parametrize("field", ["name", "student_number", "university", "research_topic"])
def test_profile_refuses_fields_the_rules_do_not_need(field):
    with pytest.raises(ValidationError):
        TypeAdapter(Profile).validate_python({"degree_level": "master", field: "x"})


def test_profile_refuses_grade_outside_its_scale():
    grade = {"value": 4.5, "best": 4, "passing": 2}
    with pytest.raises(ValidationError):
        TypeAdapter(Profile).validate_python({"degree_level": "master", "grade": grade})
