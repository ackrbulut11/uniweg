"""From the flat answer of the model to a requirement value."""

import pytest

from app.extraction.schema import build_schema, to_value

TARGET = "2027-winter"


def answer(field, **data):
    schema = build_schema("master")
    parsed = schema.model_validate({field: {"found": True, "source": 1, "quote": "x"} | data})
    return getattr(parsed, field)


def value(field, kind, **data):
    return to_value(kind, answer(field, **data), TARGET).value


def test_schema_has_one_entry_per_field_of_the_degree():
    assert {"min_grade", "subject_ects", "availability"} <= set(
        build_schema("master").model_fields
    )
    assert "supervisor" in build_schema("doctorate").model_fields


def test_model_has_to_answer_every_field_but_a_missing_one_is_noticed():
    schema = build_schema("master")
    assert set(schema.model_json_schema()["required"]) == set(schema.model_fields)
    assert schema.model_validate({}).min_grade is None


def test_numbers_keep_their_decimals():
    assert value("min_grade", "grade", max_grade=2.5)["max_grade"] == "2.5"
    assert value("min_grade", "grade", no_limit=True) == {"max_grade": None}


def test_language_certificates():
    result = value(
        "german",
        "language",
        required=True,
        certificates=[
            {"test": "dsh", "score": 2},
            {"test": "testdaf", "score": 4},
            {"test": "testdaf", "testdaf_sections": [4, 4, 3, 4]},
            {"test": "cefr", "cefr_level": "C1"},
        ],
    )
    assert result["accepted"] == [
        {"test": "dsh", "level": 2},
        {"test": "testdaf", "reading": 4, "listening": 4, "writing": 4, "speaking": 4},
        {"test": "testdaf", "reading": 4, "listening": 4, "writing": 3, "speaking": 4},
        {"test": "cefr", "level": "C1"},
    ]
    assert value("german", "language", required=False) == {"required": False}


def test_subject_area_outside_the_list_makes_the_value_ambiguous():
    result = to_value(
        "subject_ects",
        answer(
            "subject_ects",
            areas=[{"area": "mathematics", "min_ects": 20}],
            other_areas="Datenbanken 5 ECTS",
        ),
        TARGET,
    )
    assert result.ambiguous
    assert "Datenbanken 5 ECTS" in result.note


def test_dates_of_the_target_intake_are_chosen():
    result = value(
        "application_deadline",
        "deadline",
        dates=[
            {"audience": "all", "day": 15, "month": 1, "year": None, "season": "summer"},
            {"audience": "all", "day": 30, "month": 6, "year": None, "season": "winter"},
        ],
    )
    assert result["intake"] == "2027-winter"
    assert [e["date"] for e in result["entries"]] == ["2027-06-30"]
    assert result["year_stated"] is False


def test_dates_of_another_intake_are_kept_when_there_is_nothing_else():
    dates = [{"audience": "all", "day": 22, "month": 1, "year": 2027, "season": "summer"}]
    assert value("application_deadline", "deadline", dates=dates)["intake"] == "2027-summer"


def test_date_without_day_or_season_is_ambiguous_and_not_guessed():
    for gap in ({"day": None}, {"season": None}):
        date = {"audience": "all", "day": 1, "month": 6, "year": 2027, "season": "winter"} | gap
        result = to_value("start_date", answer("application_start", dates=[date]), TARGET)
        assert result.ambiguous and result.value is None and result.note


def test_found_without_a_usable_value_is_an_error():
    with pytest.raises(ValueError):
        value("total_ects", "ects")
    with pytest.raises(ValueError):
        value("application_deadline", "deadline", dates=[])


def test_ambiguous_without_a_value_is_allowed():
    result = to_value("ects", answer("total_ects", ambiguous=True, note="Çelişki var."), TARGET)
    assert (result.value, result.ambiguous, result.note) == (None, True, "Çelişki var.")
