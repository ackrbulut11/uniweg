import pytest

from app.domain.contradictions import differing_sentence
from app.domain.values import parse_value

FREE = ("tuition_non_eu", "tuition", {"charged": False})
PAID = ("tuition_non_eu", "tuition", {"charged": True, "eur_per_semester": "1500"})
JULY = (
    "application_deadline",
    "deadline",
    {
        "type": "fixed",
        "intake": "2027-winter",
        "entries": [{"audience": "all", "date": "2027-07-15"}],
        "year_stated": False,
    },
)
GRADE = ("min_grade", "grade", {"max_grade": "2.5"})
ENGLISH = ("english", "language", {"required": True, "accepted": [{"test": "cefr", "level": "B2"}]})
ECTS = ("total_ects", "ects", {"min_ects": 180})


def differs(requirement, text, heading=""):
    field, kind, raw = requirement
    return differing_sentence(field, kind, parse_value(kind, raw), text, heading)


@pytest.mark.parametrize(
    ("requirement", "sentence"),
    [
        (FREE, "The tuition fees amount to 4,000 euros per semester."),
        (PAID, "Die Studiengebühren betragen 2.000 Euro."),
        (PAID, "There are no tuition fees at this university."),
        (JULY, "Die Bewerbungsfrist für das Wintersemester endet am 31. Mai."),
        (GRADE, "Die Gesamtnote muss mindestens 2,3 sein."),
        (ENGLISH, "Englischkenntnisse auf dem Niveau C1 sind nachzuweisen."),
        (ECTS, "Der Bachelorabschluss umfasst mindestens 210 ECTS-Punkte."),
    ],
)
def test_sentence_with_another_value_is_found(requirement, sentence):
    assert differs(requirement, f"Ein Satz davor. {sentence} Und einer danach.") == sentence


@pytest.mark.parametrize(
    ("requirement", "text"),
    [
        (PAID, "Tuition fees are 1,500 euros."),
        (JULY, "Bewerbungsschluss ist der 15. Juli."),
        (GRADE, "eine Note von 2,5 oder besser"),
        (ENGLISH, "Englisch B2"),
        (ECTS, "Bachelorabschluss mit mindestens 180 ECTS"),
    ],
)
def test_same_value_is_no_contradiction(requirement, text):
    assert differs(requirement, text) is None


@pytest.mark.parametrize(
    ("requirement", "text"),
    [
        # Other money, other semesters, other languages and other tests.
        (FREE, "Der Semesterbeitrag beträgt 182 Euro, Studiengebühren gibt es nicht."),
        (PAID, "There are no tuition fees for EU citizens."),
        (JULY, "Die Bewerbungsfrist für das Sommersemester endet am 15. Januar."),
        (JULY, "Die Vorlesungen beginnen am 12. Oktober."),
        # Half a year away is the deadline of the other semester, even if it is not named.
        (JULY, "The deadline is January 15, 2027."),
        (PAID, "Tuition fees are between 1,000 and 6,000 euros per semester."),
        (PAID, "No tuition fees are due for:"),
        (GRADE, "Der Prüfende vergibt eine Note nach den Notenstufen 1,0; 1,3; 4,0."),
        (GRADE, "Englisch: IELTS mit der Note 3,5"),
        (ENGLISH, "Deutschkenntnisse auf dem Niveau C1"),
        (ENGLISH, "| Informatik | Deutsch B2 | Englisch C1 |"),
        (ECTS, "Die Masterarbeit umfasst 30 ECTS-Punkte."),
        (ECTS, "Der Bachelor enthält mindestens 30 ECTS in Mathematik."),
    ],
)
def test_sentence_about_something_else_is_no_contradiction(requirement, text):
    assert differs(requirement, text) is None


def test_heading_says_what_a_date_is_about():
    assert differs(JULY, "31. Mai", heading="Master KI > Bewerbungsfrist") == "31. Mai"
    assert differs(JULY, "31. Mai", heading="Bewerbungsfrist > Vorlesungszeit") is None


def test_line_breaks_of_a_pdf_do_not_cut_the_sentence():
    text = "Die Studiengebühren\nbetragen 2.000\nEuro."
    assert differs(PAID, text) == "Die Studiengebühren betragen 2.000 Euro."


def test_kinds_without_a_comparison_are_left_alone():
    value = parse_value("uni_assist", {"uni_assist": True, "vpd": False})
    assert differing_sentence("uni_assist", "uni_assist", value, "VPD required", "") is None
