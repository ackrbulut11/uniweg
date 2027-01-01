"""One requirement against one profile."""

import pytest
from builders import INTAKE, TAU_GRADE, TODAY, deadline, language, master, requirement, testdaf

from app.domain.rules import Status, evaluate


def status(req, profile):
    return evaluate(req, profile, TODAY, INTAKE).status


# --- What an unapproved, missing or ambiguous value may do


@pytest.mark.parametrize("review_status", ["pending", "rejected"])
@pytest.mark.parametrize("ects", [240, 100])
def test_unapproved_value_is_always_unclear(review_status, ects):
    req = requirement(value={"min_ects": 180}, review_status=review_status)
    assert status(req, master(total_ects=ects)) is Status.UNCLEAR


def test_passed_deadline_does_not_eliminate_until_approved():
    assert status(deadline("2027-01-01", review_status="pending"), master()) is Status.UNCLEAR


def test_value_absent_from_source_is_unclear():
    assert status(requirement(value=None), master(total_ects=240)) is Status.UNCLEAR


def test_ambiguous_value_is_unclear_even_when_approved():
    req = requirement(value={"min_ects": 180}, ambiguous=True)
    assert status(req, master(total_ects=240)) is Status.UNCLEAR


def test_text_field_without_a_rule_is_unclear():
    assert status(requirement("x", "text", {"text": "..."}), master()) is Status.UNCLEAR


# --- Credits and grade


@pytest.mark.parametrize(
    ("ects", "expected"),
    [(180, Status.MET), (179, Status.MISSING), (None, Status.UNCLEAR)],
)
def test_total_ects(ects, expected):
    assert status(requirement(value={"min_ects": 180}), master(total_ects=ects)) is expected


@pytest.mark.parametrize(
    ("limit", "expected"),
    [("2.5", Status.MET), ("2.4", Status.UNCLEAR), ("2.3", Status.MISSING), (None, Status.MET)],
)
def test_grade_limit(limit, expected):
    req = requirement("min_grade", "grade", {"max_grade": limit})
    assert status(req, master(grade=TAU_GRADE)) is expected  # 2.425 in the German system


def test_grade_is_unclear_when_not_entered():
    req = requirement("min_grade", "grade", {"max_grade": "2.5"})
    assert status(req, master()) is Status.UNCLEAR


SUBJECTS = {
    "areas": [
        {"area": "mathematics", "min_ects": 30},
        {"area": "computer_science", "min_ects": 60},
    ]
}


@pytest.mark.parametrize(
    ("entered", "expected"),
    [
        ({"mathematics": 30, "computer_science": 60}, Status.MET),
        ({"mathematics": 30}, Status.UNCLEAR),
        ({}, Status.UNCLEAR),
        ({"mathematics": 29}, Status.MISSING),
        ({"mathematics": 29, "computer_science": 60}, Status.MISSING),
    ],
)
def test_subject_ects(entered, expected):
    req = requirement("subject_ects", "subject_ects", SUBJECTS)
    assert status(req, master(subject_ects=entered)) is expected


# --- Language

ALL_FOURS = testdaf(4, 4, 4, 4)


@pytest.mark.parametrize("section", range(4))
def test_testdaf_sections_are_checked_one_by_one(section):
    scores = [5, 5, 5, 5]
    scores[section] = 3  # the sum is still above 16
    profile = master(german=testdaf(*scores))
    assert status(language("german", ALL_FOURS), profile) is Status.MISSING


def test_testdaf_exactly_at_the_minimum():
    assert status(language("german", ALL_FOURS), master(german=ALL_FOURS)) is Status.MET


def test_any_accepted_certificate_is_enough():
    req = language("german", ALL_FOURS, {"test": "dsh", "level": 2})
    assert status(req, master(german={"test": "dsh", "level": 2})) is Status.MET


def test_named_test_below_its_minimum_is_missing_despite_other_options():
    req = language("german", ALL_FOURS, {"test": "dsh", "level": 2})
    assert status(req, master(german=testdaf(4, 3, 4, 3))) is Status.MISSING


def test_certificate_the_source_does_not_list_is_unclear():
    req = language("german", {"test": "cefr", "level": "B2"})
    assert status(req, master(german=ALL_FOURS)) is Status.UNCLEAR


@pytest.mark.parametrize(
    ("accepted", "own"),
    [
        ({"test": "toefl_ibt_120", "total": 80}, {"test": "toefl_ibt_6", "total": 6}),
        ({"test": "toefl_ibt_6", "total": 4}, {"test": "toefl_ibt_120", "total": 120}),
    ],
)
def test_toefl_scales_are_never_converted(accepted, own):
    assert status(language("english", accepted), master(english=own)) is Status.UNCLEAR


@pytest.mark.parametrize(
    ("level", "expected"), [("B2", Status.MISSING), ("C1", Status.MET), ("C2", Status.MET)]
)
def test_cefr_levels_are_ordered(level, expected):
    req = language("english", {"test": "cefr", "level": "C1"})
    assert status(req, master(english={"test": "cefr", "level": level})) is expected


def test_no_certificate_is_missing_only_if_language_is_required():
    assert status(language("german", ALL_FOURS), master()) is Status.MISSING
    not_required = requirement("german", "language", {"required": False})
    assert status(not_required, master()) is Status.MET


# --- Tuition

FREE = {"charged": False}
PAID = {"charged": True}  # the source names no amount
PAID_500 = {"charged": True, "eur_per_semester": "500"}


@pytest.mark.parametrize(
    ("value", "is_eu", "max_tuition", "expected"),
    [
        (FREE, None, 0, Status.MET),
        (PAID_500, True, 0, Status.MET),
        (PAID_500, False, None, Status.MET),
        (PAID_500, False, 500, Status.MET),  # the limit itself is still fine
        (PAID_500, False, 499, Status.ELIMINATED),
        (PAID_500, False, 0, Status.ELIMINATED),
        (PAID, False, None, Status.MET),
        (PAID, False, 0, Status.ELIMINATED),
        (PAID, False, 1000, Status.UNCLEAR),
        (PAID_500, None, 500, Status.MET),  # fits whatever the citizenship is
        (PAID_500, None, 300, Status.UNCLEAR),
        (PAID, None, 0, Status.UNCLEAR),
        (PAID, None, 1000, Status.UNCLEAR),
    ],
)
def test_tuition(value, is_eu, max_tuition, expected):
    req = requirement("tuition_non_eu", "tuition", value)
    assert status(req, master(is_eu_citizen=is_eu, max_tuition=max_tuition)) is expected


@pytest.mark.parametrize(
    ("value", "max_tuition", "parts"),
    [
        (PAID_500, 300, ["500 €", "300 €"]),
        (PAID_500, 0, ["500 €", "yalnızca ücretsiz"]),
        (PAID, 300, ["Kaynakta tutar yazmıyor", "300 €"]),
    ],
)
def test_tuition_reason_names_amount_and_limit(value, max_tuition, parts):
    req = requirement("tuition_non_eu", "tuition", value)
    profile = master(is_eu_citizen=False, max_tuition=max_tuition)
    reason = evaluate(req, profile, TODAY, INTAKE).reason
    assert all(part in reason for part in parts), reason


# --- Dates


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        ("2027-01-14", Status.ELIMINATED),
        ("2027-01-15", Status.MET),  # the last day still counts
        ("2027-07-15", Status.MET),
    ],
)
def test_deadline_of_the_target_intake(day, expected):
    assert status(deadline(day), master()) is expected


@pytest.mark.parametrize("day", ["2026-07-15", "2027-07-15"])
def test_date_of_another_intake_is_an_estimate(day):
    outcome = evaluate(deadline(day, intake="2026-winter"), master(), TODAY, INTAKE)
    assert outcome.status is Status.UNCLEAR
    assert "tahmini" in outcome.reason


TWO_DATES = {
    "type": "fixed",
    "intake": INTAKE,
    "entries": [
        {"audience": "non_eu", "date": "2027-01-10"},
        {"audience": "eu", "date": "2027-07-15"},
    ],
}


@pytest.mark.parametrize(
    ("is_eu", "expected"),
    [(False, Status.ELIMINATED), (True, Status.MET), (None, Status.UNCLEAR)],
)
def test_deadline_depends_on_citizenship(is_eu, expected):
    req = requirement("application_deadline", "deadline", TWO_DATES)
    assert status(req, master(is_eu_citizen=is_eu)) is expected


def test_deadline_that_covers_only_the_other_group_is_unclear():
    req = deadline("2027-07-15", audience="eu")
    assert status(req, master(is_eu_citizen=False)) is Status.UNCLEAR


def test_rolling_application_is_met():
    assert status(requirement("d", "deadline", {"type": "rolling"}), master()) is Status.MET


def test_future_start_date_does_not_count_against_the_applicant():
    value = {
        "type": "fixed",
        "intake": INTAKE,
        "entries": [{"audience": "all", "date": "2027-04-01"}],
    }
    assert status(requirement("s", "start_date", value), master()) is Status.MET


# --- Applying before graduation, uni-assist, closed programs


@pytest.mark.parametrize(
    ("value", "profile", "expected"),
    [
        ({"allowed": False}, {"degree_completed": True}, Status.MET),
        ({"allowed": False}, {"degree_completed": False}, Status.MISSING),
        ({"allowed": False}, {}, Status.UNCLEAR),
        ({"allowed": True}, {}, Status.MET),
        ({"allowed": True, "min_ects": 140}, {"current_ects": 140}, Status.MET),
        ({"allowed": True, "min_ects": 140}, {"current_ects": 139}, Status.MISSING),
        ({"allowed": True, "min_ects": 140}, {}, Status.UNCLEAR),
        ({"allowed": True, "min_ects": 140}, {"degree_completed": True}, Status.MET),
    ],
)
def test_application_before_graduation(value, profile, expected):
    req = requirement("early", "early_application", value)
    assert status(req, master(**profile)) is expected


def test_uni_assist_is_a_step_not_an_obstacle():
    req = requirement("uni_assist", "uni_assist", {"uni_assist": True, "vpd": True})
    assert status(req, master()) is Status.MET


@pytest.mark.parametrize(("is_open", "expected"), [(True, Status.MET), (False, Status.ELIMINATED)])
def test_closed_program_is_eliminated(is_open, expected):
    assert status(requirement("a", "availability", {"open": is_open}), master()) is expected


def test_date_without_a_year_in_the_source_says_so():
    outcome = evaluate(deadline("2027-07-15", year_stated=False), master(), TODAY, INTAKE)
    assert outcome.status is Status.MET
    assert "kaynakta yıl yazmıyor" in outcome.reason
