"""A real quote must also contain the value that is claimed from it."""

import pytest

from app.domain.evidence import missing_from_quote
from app.domain.values import parse_value


def missing(kind, value, quote):
    return missing_from_quote(parse_value(kind, value), quote)


def dated(day, **extra):
    return {
        "type": "fixed",
        "intake": "2027-winter",
        "entries": [{"audience": "all", "date": day}],
    } | extra


@pytest.mark.parametrize(
    ("kind", "value", "quote"),
    [
        ("grade", {"max_grade": "2.5"}, "mit der Note 2,5 oder besser"),
        ("grade", {"max_grade": "3.0"}, "a grade of 3.0 or better"),
        ("grade", {"max_grade": "3"}, "Note 3,0"),
        ("ects", {"min_ects": 180}, "von 180 ECTS-Punkten"),
        ("tuition", {"charged": True, "eur_per_semester": "4000"}, "amount to 4000€ per"),
        ("tuition", {"charged": True, "eur_per_semester": "4000"}, "Yes | 4,000 euros"),
        ("tuition", {"charged": True, "eur_per_semester": "4000"}, "4.000 Euro"),
        ("tuition", {"charged": False}, "There are no tuition fees"),
        (
            "language",
            {"required": True, "accepted": [{"test": "dsh", "level": 2}]},
            "Deutsch (DSH2)",
        ),
        (
            "language",
            {
                "required": True,
                "accepted": [
                    {"test": "cefr", "level": "B2"},
                    {"test": "ielts", "overall": "6.0"},
                    {"test": "toefl_ibt_120", "total": 80},
                ],
            },
            "Niveau B2, IELTS 6,0 oder TOEFL 80",
        ),
        ("start_date", dated("2027-06-01"), "ab 1. Juni 2027"),
        ("deadline", dated("2027-07-15"), "bis 15.07.2027"),
        ("deadline", dated("2027-01-22"), "01.12.26 – 22.01.27*"),
        ("deadline", dated("2027-04-30"), "March 1 through April 30, 2027"),
        ("deadline", dated("2027-07-15", year_stated=False), "bis zum 15.7. eingereicht"),
        ("deadline", dated("2027-03-15", year_stated=False), "bis 15. März"),
        # Another date of the same row is written with the name of its month.
        (
            "start_date",
            dated("2027-01-23", year_stated=False),
            "23.1.-15.3. (WS)/ end of Aug.-31.10. (SS)",
        ),
        ("deadline", dated("2027-07-15"), "1. bis 15. Juli 2027"),
        ("deadline", dated("2027-07-15"), "by 15th of July 2027"),
        ("deadline", dated("2027-07-15"), "Wintersemester 2026/27, bis 15.07."),
        ("deadline", {"type": "rolling"}, "jederzeit"),
        ("early_application", {"allowed": True, "min_ects": 150}, "mindestens 150 ECTS"),
        ("uni_assist", {"uni_assist": True, "vpd": False}, "Bewerbung über uni-assist"),
        ("uni_assist", {"uni_assist": False, "vpd": True}, "eine Vorprüfungsdokumentation"),
        ("uni_assist", {"uni_assist": False, "vpd": False}, "Apply in our own portal"),
    ],
)
def test_value_that_is_in_the_quote(kind, value, quote):
    assert missing(kind, value, quote) == []


@pytest.mark.parametrize(
    ("kind", "value", "quote", "expected"),
    [
        ("grade", {"max_grade": "2.5"}, "mit der Note 2,0 oder besser", ["2,5"]),
        ("ects", {"min_ects": 18}, "von 180 ECTS-Punkten", ["18"]),
        (
            "subject_ects",
            {
                "areas": [
                    {"area": "mathematics", "min_ects": 30},
                    {"area": "computer_science", "min_ects": 70},
                ]
            },
            "30 ECTS Mathematik",
            ["70"],
        ),
        (
            "language",
            {"required": True, "accepted": [{"test": "cefr", "level": "C1"}]},
            "Niveau B2",
            ["C1"],
        ),
        (
            "language",
            {
                "required": True,
                "accepted": [
                    {"test": "testdaf", "reading": 4, "listening": 4, "writing": 3, "speaking": 4}
                ],
            },
            "TestDaF mindestens TDN 4",
            ["3"],
        ),
        ("deadline", dated("2027-07-15"), "bis zum 15. Mai 2027", ["15 Temmuz"]),
        ("deadline", dated("2027-07-15"), "bis zum 15. Juli", ["2027"]),
        ("deadline", dated("2027-07-15", year_stated=False), "15. Mai, Abschnitt 7", ["15 Temmuz"]),
        ("deadline", dated("2027-07-15"), "bis Juli 2027", ["15 Temmuz"]),
        # The day of one date and the month of another are not a date of the source.
        ("deadline", dated("2027-06-15"), "01.06.2027 - 15.07.2027", ["15 Haziran"]),
        ("deadline", dated("2027-04-01"), "March 1 through April 30, 2027", ["1 Nisan"]),
        ("deadline", dated("2027-07-27"), "bis 27. Juli", ["2027"]),
        (
            "uni_assist",
            {"uni_assist": True, "vpd": True},
            "Internationale müssen sich gesondert bewerben",
            ["uni-assist", "VPD"],
        ),
        # 1.500 is money in the thousands, never one and a half.
        ("tuition", {"charged": True, "eur_per_semester": "1.5"}, "1.500 €", ["1,5"]),
    ],
)
def test_value_that_is_not_in_the_quote(kind, value, quote, expected):
    assert missing(kind, value, quote) == expected


def test_numbers_in_a_free_text_summary_must_be_in_the_quote():
    summary = parse_value("text", {"text": "Ayda 992 €, en çok 18 ay."})
    assert missing_from_quote(summary, "a scholarship of 992 euros for up to 18 months") == []
    assert missing_from_quote(summary, "a scholarship of 992 euros monthly") == ["18"]
