from datetime import date

import pytest

from app.domain.intakes import resolve


@pytest.mark.parametrize(
    ("day", "month", "year", "season", "expected"),
    [
        (15, 7, 2027, "winter", (date(2027, 7, 15), "2027-winter")),
        # Applications for a winter term can open in the year before it starts.
        (1, 12, 2026, "winter", (date(2026, 12, 1), "2027-winter")),
        (22, 1, 2027, "summer", (date(2027, 1, 22), "2027-summer")),
        (1, 12, 2026, "summer", (date(2026, 12, 1), "2027-summer")),
        (15, 7, 2026, "winter", (date(2026, 7, 15), "2026-winter")),
        # Without a year, the date is taken for the target year.
        (15, 7, None, "winter", (date(2027, 7, 15), "2027-winter")),
        (1, 12, None, "winter", (date(2026, 12, 1), "2027-winter")),
        (15, 1, None, "summer", (date(2027, 1, 15), "2027-summer")),
        (31, 10, None, "summer", (date(2026, 10, 31), "2027-summer")),
    ],
)
def test_date_belongs_to_an_intake(day, month, year, season, expected):
    assert resolve(day, month, year, season, target="2027-winter") == expected


def test_impossible_date_is_an_error():
    with pytest.raises(ValueError):
        resolve(31, 6, 2027, "winter", target="2027-winter")
