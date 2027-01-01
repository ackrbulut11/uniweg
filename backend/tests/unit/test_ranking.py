"""Whole programs: combining requirements, OR groups, order and the TestDaF what-if."""

from datetime import date

from builders import INTAKE, TODAY, deadline, language, master, program, requirement, testdaf

from app.domain.ranking import compare, rank
from app.domain.rules import Status

GERMAN = {"test": "cefr", "level": "B2"}
ENGLISH = {"test": "cefr", "level": "C1"}


def run(profile, *programs):
    return rank(list(programs), profile, TODAY, INTAKE)


def ects(minimum, **overrides):
    return requirement(value={"min_ects": minimum}, **overrides)


def test_worst_requirement_decides():
    met, unclear = ects(180, field="a"), ects(180, field="b", review_status="pending")
    missing, eliminated = ects(300, field="c"), deadline("2027-01-01")
    profile = master(total_ects=240)
    cases = [
        ([met], Status.MET),
        ([met, unclear], Status.UNCLEAR),
        ([met, unclear, missing], Status.MISSING),
        ([met, unclear, missing, eliminated], Status.ELIMINATED),
    ]
    for requirements, expected in cases:
        assert run(profile, program(*requirements))[0].status is expected


def test_program_without_requirements_is_unclear():
    assert run(master(), program())[0].status is Status.UNCLEAR


def test_reason_names_the_deciding_requirement():
    result = run(master(total_ects=100), program(ects(180, label="Toplam AKTS")))[0]
    assert result.reason.startswith("Toplam AKTS:")


def test_either_language_satisfies_an_or_group():
    both = program(
        language("german", GERMAN, alternative_group="language"),
        language("english", ENGLISH, alternative_group="language"),
    )
    assert run(master(english=ENGLISH), both)[0].status is Status.MET
    assert run(master(german=GERMAN), both)[0].status is Status.MET
    assert run(master(), both)[0].status is Status.MISSING


def test_or_group_with_one_unclear_path_is_unclear():
    both = program(
        language("german", GERMAN, alternative_group="language"),
        language("english", ENGLISH, alternative_group="language"),
    )
    own = {"test": "toefl_ibt_120", "total": 100}
    assert run(master(english=own), both)[0].status is Status.UNCLEAR


def test_unapproved_group_member_is_not_waived():
    # The group itself may be wrong: the program could require both languages.
    both = program(
        language("german", GERMAN, alternative_group="language", review_status="pending"),
        language("english", ENGLISH, alternative_group="language"),
    )
    assert run(master(english=ENGLISH), both)[0].status is Status.UNCLEAR


def test_languages_without_a_group_are_both_needed():
    both = program(language("german", GERMAN), language("english", ENGLISH))
    assert run(master(english=ENGLISH), both)[0].status is Status.MISSING


def test_order_is_status_then_nearest_deadline():
    ok = ects(180)
    results = run(
        master(total_ects=240),
        program(ects(300), deadline("2027-02-01"), program_id="missing"),
        program(ok, deadline("2027-07-15"), program_id="late"),
        program(ok, deadline("2027-05-15"), program_id="early"),
        program(ok, requirement("d", "deadline", {"type": "rolling"}), program_id="rolling"),
        program(ok, deadline("2026-02-01", intake="2026-winter"), program_id="estimated"),
        program(ok, deadline("2027-01-01"), program_id="passed"),
    )
    assert [r.program_id for r in results] == [
        "early",
        "late",
        "rolling",
        "estimated",
        "missing",
        "passed",
    ]


def test_old_deadline_is_marked_as_estimate():
    old = run(master(), program(deadline("2026-07-15", intake="2026-winter")))[0]
    assert old.deadline.date == date(2026, 7, 15)
    assert old.deadline.is_estimate


def test_unapproved_deadline_is_not_shown_as_certain():
    result = run(master(), program(deadline("2027-07-15", review_status="pending")))[0]
    assert result.deadline.is_estimate


def test_other_degree_levels_are_left_out():
    assert run(master(), program(ects(180), degree_level="bachelor")) == []


def test_study_area_is_reported_but_does_not_change_the_status():
    result = run(master(total_ects=240, study_areas=["law"]), program(ects(180)))[0]
    assert result.status is Status.MET
    assert result.area_match is False


def test_what_if_also_reports_a_requirement_when_another_one_still_blocks():
    fours = testdaf(4, 4, 4, 4)
    blocked = program(language("german", fours, label="Almanca"), ects(300, label="Toplam AKTS"))
    now = master(total_ects=240, german=testdaf(4, 3, 4, 3))
    goal = now.model_copy(update={"german": master(german=fours).german})
    [change] = compare([blocked], now, goal, TODAY, INTAKE)
    assert (change.before, change.after) == (Status.MISSING, Status.MISSING)
    assert [(c.label, c.before, c.after) for c in change.checks] == [
        ("Almanca", Status.MISSING, Status.MET)
    ]
    assert change.reason.startswith("Toplam AKTS:")


def test_what_if_leaves_out_programs_without_any_change():
    fours, threes = testdaf(4, 4, 4, 4), testdaf(3, 3, 3, 3)
    programs = [
        program(language("german", fours), program_id="opens"),
        program(language("german", threes), program_id="already-met"),
    ]
    now = master(german=testdaf(3, 4, 4, 4))
    goal = now.model_copy(update={"german": master(german=fours).german})
    changes = compare(programs, now, goal, TODAY, INTAKE)
    assert [(c.program_id, c.before, c.after) for c in changes] == [
        ("opens", Status.MISSING, Status.MET)
    ]


def test_deadline_without_a_year_in_the_source_is_an_estimate():
    [result] = run(master(), program(deadline("2027-07-15", year_stated=False)))
    assert result.deadline.is_estimate


def test_note_of_a_requirement_is_passed_on():
    [result] = run(master(total_ects=240), program(ects(180, note="Ek dersle tamamlanabilir.")))
    assert result.checks[0].note == "Ek dersle tamamlanabilir."


def test_a_language_that_is_not_needed_does_not_replace_the_other_one():
    no_english = requirement(
        "english", "language", {"required": False}, alternative_group="language"
    )
    german = language("german", GERMAN, alternative_group="language")
    [result] = run(master(), program(no_english, german))
    assert [c.status for c in result.checks] == ["met", "missing"]
