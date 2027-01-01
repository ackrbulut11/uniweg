"""Modified Bavarian formula. The result is an estimate; the university decides."""

from decimal import ROUND_DOWN, Decimal
from enum import Enum


class GradeCheck(Enum):
    MET = "met"
    NOT_MET = "not_met"
    DEPENDS_ON_ROUNDING = "depends_on_rounding"


def bavarian_grade(grade: Decimal, best: Decimal, passing: Decimal) -> Decimal:
    """1 + 3 * (Nmax - Nd) / (Nmax - Nmin); best is Nmax, passing is Nmin."""
    if best == passing:
        raise ValueError("best and passing grade must differ")
    if not min(best, passing) <= grade <= max(best, passing):
        raise ValueError("grade is outside the scale")
    return 1 + 3 * (best - grade) / (best - passing)


def check_max_grade(german_grade: Decimal, limit: Decimal) -> GradeCheck:
    """Lower is better in Germany, so the grade must not exceed the limit."""
    if german_grade <= limit:
        return GradeCheck.MET
    if german_grade.quantize(Decimal("0.1"), rounding=ROUND_DOWN) <= limit:
        return GradeCheck.DEPENDS_ON_ROUNDING
    return GradeCheck.NOT_MET
