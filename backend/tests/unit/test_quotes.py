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
