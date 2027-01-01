import pytest

from app.domain.quotes import quote_in_source

SOURCE = "Die Gesamtnote muss mindes-\ntens 2,5   betragen.\nDer Master-Studiengang umfasst 120 ECTS."


@pytest.mark.parametrize(
    "quote",
    [
        "Die Gesamtnote muss mindestens 2,5 betragen.",
        "mindestens 2,5\nbetragen",
        "Master-Studiengang umfasst 120 ECTS",
        "Master-\nStudiengang",
        "Master\u00adStudiengang umfasst\u00a0120 ECTS",
    ],
)
def test_layout_differences_are_ignored(quote):
    assert quote_in_source(quote, SOURCE)


@pytest.mark.parametrize(
    "quote",
    [
        "mindestens 2,7 betragen",
        "die gesamtnote muss",  # case is a real difference
        "umfasst 12",  # cuts a number in half
        "mindestens 2",  # cuts 2,5 in half
        "20 ECTS",
        "",
        " \n ",
        "...",
    ],
)
def test_anything_else_is_rejected(quote):
    assert not quote_in_source(quote, SOURCE)


def test_hyphen_between_digits_is_never_dropped():
    assert not quote_in_source("15.05", "Frist 15-05")
    assert not quote_in_source("1-5", "Platz 15")


def test_sentence_number_of_a_regulation_may_stand_right_before_the_quote():
    source = "(3) 1Der Antrag ist schriftlich. 2Die Sprachkenntnisse sind nachzuweisen."
    assert quote_in_source("Die Sprachkenntnisse sind nachzuweisen.", source)
    assert quote_in_source("2Die Sprachkenntnisse", source)
    assert quote_in_source("Die Sprachkenntnisse", source.replace("2Die", "²Die"))
    # Still no match inside a word or a number.
    assert not quote_in_source("kenntnisse sind", source)
    assert not quote_in_source("5 ECTS", "mindestens 15 ECTS")
    assert not quote_in_source("5 oder besser", "Note 2,5 oder besser")


@pytest.mark.parametrize("quote", ["der Note 2,", "Gebühr 1."])
def test_quote_must_not_end_inside_a_number(quote):
    assert not quote_in_source(quote, "der Note 2,5 oder besser, Gebühr 1.500 €")


def test_quote_may_end_with_the_full_stop_of_a_date():
    assert quote_in_source("bis zum 15.07.", "bis zum 15.07. möglich")
