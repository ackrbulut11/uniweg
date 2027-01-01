"""Which intake a date belongs to, such as 2027-winter. An intake is named after the
year in which it starts: winter in October, summer in April."""

from datetime import date
from typing import Literal

Season = Literal["winter", "summer"]

# Last month in which applications for an intake are still possible. Later months
# already belong to the intake of the following year.
_LAST_MONTH = {"winter": 10, "summer": 5}


def resolve(
    day: int, month: int, year: int | None, season: Season, target: str
) -> tuple[date, str]:
    """The full date and its intake. Many pages repeat "until 15 July" every year and
    state no year; such a date is taken for the intake in the target year."""
    opens_year_before = month > _LAST_MONTH[season]
    if year is None:
        intake_year = int(target.split("-")[0])
        year = intake_year - opens_year_before
    else:
        intake_year = year + opens_year_before
    return date(year, month, day), f"{intake_year}-{season}"
