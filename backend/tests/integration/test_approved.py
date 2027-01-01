"""Values a person approved outside the app get the same checks as all others."""

import pytest
from test_extraction import Setup

from app import queries
from app.approved import differing, load_approved
from app.domain.notation import parse
from app.evaluation.answer_key import Expected
from app.requirements import RejectedValue, correct_requirement, load_programs
from app.seed_examples import seed_examples


@pytest.fixture
def setup(conn):
    return Setup(conn)


def key(**answers):
    return {"a-ki": answers}


ECTS = Expected("value", parse("ects", "180", "2027-winter"))
QUOTE = "Bachelor mit 180 ECTS-Punkten"


def test_value_is_approved_with_its_quote_and_note(setup):
    evidence = key(total_ects={"quote": [QUOTE], "note": "Ek dersle tamamlanabilir."})
    assert load_approved(setup.conn, key(total_ects=ECTS), evidence) == ["a-ki/total_ects"]
    stored = setup.stored("total_ects")
    assert stored.review_status == "approved"
    assert (stored.value.min_ects, stored.evidence.quote) == (180, QUOTE)
    assert stored.note == "Ek dersle tamamlanabilir."


def test_absent_value_needs_no_quote(setup):
    load_approved(setup.conn, key(german=Expected("absent")), key())
    stored = setup.stored("german")
    assert (stored.review_status, stored.value) == ("approved", None)


@pytest.mark.parametrize(
    "quote", [[], ["Bachelor mit 210 ECTS-Punkten"], ["Bachelor"]], ids=["none", "invented", "no number"]
)
def test_nothing_is_stored_when_one_value_is_not_proven(setup, quote):
    answers = key(german=Expected("absent"), total_ects=ECTS)
    with pytest.raises(RejectedValue, match="a-ki/total_ects"):
        load_approved(setup.conn, answers, key(total_ects={"quote": quote}))
    assert setup.stored("german").review_status == "absent"


def test_a_value_approved_in_the_app_is_kept(setup):
    correct_requirement(setup.conn, "a-ki", "total_ects", "180", "180 ECTS-Punkten")
    evidence = key(total_ects={"quote": [QUOTE]})
    assert load_approved(setup.conn, key(total_ects=ECTS), evidence) == []
    assert setup.stored("total_ects").evidence.quote == "180 ECTS-Punkten"


def test_a_kept_value_that_differs_from_the_key_is_reported(setup):
    correct_requirement(setup.conn, "a-ki", "total_ects", "180", "180 ECTS-Punkten")
    assert differing(setup.conn, key(total_ects=ECTS)) == []
    other = Expected("value", parse("ects", "210", "2027-winter"))
    assert differing(setup.conn, key(total_ects=other, german=None)) == ["a-ki/total_ects"]


def test_either_language_forms_a_group(setup):
    absent = Expected("absent", has_alternative=True)
    load_approved(setup.conn, key(german=absent, english=absent), key())
    groups = {setup.stored(field).alternative_group for field in ("german", "english")}
    assert len(groups) == 1 and None not in groups


def test_field_outside_the_key_can_bring_its_own_value(setup):
    evidence = key(extra_exam={"value": "Ek sınav yok.", "quote": [QUOTE]})
    load_approved(setup.conn, key(), evidence)
    assert setup.stored("extra_exam").value.text == "Ek sınav yok."


def test_examples_are_hidden_as_soon_as_there_is_a_real_program(conn):
    seed_examples(conn)
    shown = {p.is_example for p in load_programs(conn, "master")}
    assert (shown, queries.count_programs_by_degree(conn)["master"]) == ({True}, 2)
    Setup(conn)
    assert [p.program_id for p in load_programs(conn, "master")] == ["a-ki"]
    assert queries.count_programs_by_degree(conn)["master"] == 1


def test_a_corrected_note_reaches_a_value_that_is_already_approved(setup):
    evidence = key(total_ects={"quote": [QUOTE], "note": "Eski not."})
    load_approved(setup.conn, key(total_ects=ECTS), evidence)
    evidence["a-ki"]["total_ects"]["note"] = "Doğru not."
    assert load_approved(setup.conn, key(total_ects=ECTS), evidence) == []
    assert setup.stored("total_ects").note == "Doğru not."
    other = Expected("value", parse("ects", "210", "2027-winter"))
    evidence["a-ki"]["total_ects"]["note"] = "Başka değerin notu."
    load_approved(setup.conn, key(total_ects=other), evidence)
    assert setup.stored("total_ects").note == "Doğru not."
