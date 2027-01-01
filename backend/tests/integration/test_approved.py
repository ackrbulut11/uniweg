"""Values a person approved outside the app get the same checks as all others."""

from datetime import date

import pytest
from test_extraction import Setup

from app import queries
from app.approved import differing, load_approved
from app.domain.notation import parse
from app.evaluation.answer_key import Expected
from app.requirements import (
    RejectedValue,
    correct_requirement,
    load_programs,
    record_requirement,
    withdraw_outdated,
)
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


def test_a_rejected_value_is_not_approved_again(setup):
    evidence = key(total_ects={"quote": [QUOTE]})
    load_approved(setup.conn, key(total_ects=ECTS), evidence)
    row = queries.get_current_requirement(setup.conn, "a-ki", "total_ects")
    queries.set_review_status(setup.conn, row["requirement_id"], "rejected")
    assert load_approved(setup.conn, key(total_ects=ECTS), evidence) == []
    assert setup.stored("total_ects").review_status == "rejected"


def test_all_quotes_of_a_value_are_kept_with_their_page(setup):
    evidence = key(total_ects={"quote": [QUOTE, "Uni A"]})
    setup.set_text("uni-a-tuition_page", "Uni A charges 1500 euros.")
    load_approved(setup.conn, key(total_ects=ECTS), evidence)
    [more] = setup.stored("total_ects").evidence.more
    assert (more.quote, more.url) == ("Uni A", "https://a.de/fees")


@pytest.mark.parametrize("changed", ["a-ki-application_page", "uni-a-tuition_page"])
def test_approval_ends_when_a_quote_is_gone_from_its_page(setup, changed):
    setup.set_text("uni-a-tuition_page", "Uni A charges 1500 euros.")
    evidence = key(total_ects={"quote": [QUOTE, "Uni A charges"]})
    load_approved(setup.conn, key(total_ects=ECTS, german=Expected("absent")), evidence)
    assert withdraw_outdated(setup.conn) == []
    setup.set_text(changed, "Bachelor mit 210 ECTS-Punkten")
    assert withdraw_outdated(setup.conn) == ["a-ki/total_ects"]
    assert setup.stored("total_ects").review_status == "pending"
    assert setup.stored("german").review_status == "approved"


def test_a_typed_value_must_be_in_its_quote(setup):
    with pytest.raises(RejectedValue, match="210"):
        correct_requirement(setup.conn, "a-ki", "total_ects", "210", QUOTE)


def test_a_typed_value_may_need_two_quotes(setup):
    setup.set_text("a-ki-application_page", "Niveau DSH-2. Oder: TestDaF mit TDN 4.")
    correct_requirement(
        setup.conn, "a-ki", "german", "DSH-2; TestDaF 4", "Niveau DSH-2.\n\nTestDaF mit TDN 4."
    )
    evidence = setup.stored("german").evidence
    assert (evidence.quote, evidence.more[0].quote) == ("Niveau DSH-2.", "TestDaF mit TDN 4.")


def test_a_correction_can_end_a_wrong_either_or(setup):
    absent = Expected("absent", has_alternative=True)
    load_approved(setup.conn, key(german=absent, english=absent), key())
    correct_requirement(setup.conn, "a-ki", "german", "kaynakta yok", None)
    assert setup.stored("german").alternative_group
    correct_requirement(setup.conn, "a-ki", "german", "kaynakta yok", None, separate=True)
    assert setup.stored("german").alternative_group is None


def test_optional_field_is_hidden_once_its_absence_is_approved(setup):
    """A program that was closed and is open again: first to be checked, then gone."""
    record_requirement(
        setup.conn, program_id="a-ki", field="availability", value=None, quote=None,
        source_version_id=None, checked_at=date(2027, 1, 1), origin="llm",
    )  # fmt: skip
    assert setup.stored("availability").review_status == "pending"
    row = queries.get_current_requirement(setup.conn, "a-ki", "availability")
    queries.set_review_status(setup.conn, row["requirement_id"], "approved")
    [program] = load_programs(setup.conn, "master")
    assert "availability" not in {r.field for r in program.requirements}
