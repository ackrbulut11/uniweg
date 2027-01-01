from decimal import Decimal as D

import pytest

from app.domain.grades import GradeCheck, bavarian_grade, check_max_grade


def test_formula_matches_hand_calculation():
    # 1 + 3 * (4.0 - 3.05) / (4.0 - 2.0) = 2.425
    assert bavarian_grade(D("3.05"), best=D("4.0"), passing=D("2.0")) == D("2.425")


def test_best_and_passing_grades_hit_the_ends_of_the_scale():
    assert bavarian_grade(D("4"), D("4"), D("2")) == D("1")
    assert bavarian_grade(D("2"), D("4"), D("2")) == D("4")


def test_german_scale_maps_to_itself():
    assert bavarian_grade(D("2.3"), best=D("1"), passing=D("4")) == D("2.3")


@pytest.mark.parametrize("grade", ["1.99", "4.01"])
def test_grade_outside_the_scale_is_rejected(grade):
    with pytest.raises(ValueError):
        bavarian_grade(D(grade), D("4"), D("2"))


def test_zero_width_scale_is_rejected():
    with pytest.raises(ValueError):
        bavarian_grade(D("4"), D("4"), D("4"))


@pytest.mark.parametrize(
    ("german", "limit", "expected"),
    [
        ("2.5", "2.5", GradeCheck.MET),
        ("2.425", "2.5", GradeCheck.MET),
        # 2.425 is above 2.4, but 2.4 once cut to one decimal: depends on the university
        ("2.425", "2.4", GradeCheck.DEPENDS_ON_ROUNDING),
        ("2.5", "2.4", GradeCheck.NOT_MET),
    ],
)
def test_limit_comparison(german, limit, expected):
    assert check_max_grade(D(german), D(limit)) is expected
