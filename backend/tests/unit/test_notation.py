import pytest

from app.domain.notation import NotationError, parse
from app.domain.values import parse_value

TARGET = "2027-winter"


@pytest.mark.parametrize(
    ("kind", "text", "value"),
    [
        ("grade", "2,5", {"max_grade": "2.5"}),
        ("grade", "sınır yok", {"max_grade": None}),
        ("language", "gerekmiyor", {"required": False}),
        ("language", "B2", {"required": True, "accepted": [{"test": "cefr", "level": "B2"}]}),
        (
            "language",
            "DSH-2; TestDaF 4 4 3 4",
            {
                "required": True,
                "accepted": [
                    {"test": "dsh", "level": 2},
                    {"test": "testdaf", "reading": 4, "listening": 4, "writing": 3, "speaking": 4},
                ],
            },
        ),
        (
            "language",
            "ielts 6,5; TOEFL 80; TOEFL 4,5; testdaf 4",
            {
                "required": True,
                "accepted": [
                    {"test": "ielts", "overall": "6.5"},
                    {"test": "toefl_ibt_120", "total": 80},
                    {"test": "toefl_ibt_6", "total": "4.5"},
                    {"test": "testdaf", "reading": 4, "listening": 4, "writing": 4, "speaking": 4},
                ],
            },
        ),
        ("ects", "180", {"min_ects": 180}),
        ("subject_ects", "yok", {"areas": []}),
        (
            "subject_ects",
            "Matematik 30; computer_science 60",
            {
                "areas": [
                    {"area": "mathematics", "min_ects": 30},
                    {"area": "computer_science", "min_ects": 60},
                ]
            },
        ),
        ("tuition", "ücretsiz", {"charged": False}),
        ("tuition", "ücretli", {"charged": True}),
        ("tuition", "1500", {"charged": True, "eur_per_semester": "1500"}),
        ("tuition", "1.500", {"charged": True, "eur_per_semester": "1500"}),
        ("deadline", "sürekli", {"type": "rolling"}),
        (
            "deadline",
            "15.07.2027",
            {
                "type": "fixed",
                "intake": TARGET,
                "entries": [{"audience": "all", "date": "2027-07-15"}],
            },
        ),
        (
            "deadline",
            "AB 15.7.; AB dışı 31.5.",
            {
                "type": "fixed",
                "intake": TARGET,
                "year_stated": False,
                "entries": [
                    {"audience": "eu", "date": "2027-07-15"},
                    {"audience": "non_eu", "date": "2027-05-31"},
                ],
            },
        ),
        (
            "start_date",
            "yaz 01.12.2026",
            {
                "type": "fixed",
                "intake": "2027-summer",
                "entries": [{"audience": "all", "date": "2026-12-01"}],
            },
        ),
        ("uni_assist", "doğrudan", {"uni_assist": False, "vpd": False}),
        ("uni_assist", "uni-assist", {"uni_assist": True, "vpd": False}),
        ("uni_assist", "VPD", {"uni_assist": False, "vpd": True}),
        ("uni_assist", "uni-assist; VPD", {"uni_assist": True, "vpd": True}),
        ("early_application", "hayır", {"allowed": False}),
        ("early_application", "evet", {"allowed": True}),
        ("early_application", "EVET 140", {"allowed": True, "min_ects": 140}),
        ("availability", "açık", {"open": True}),
        ("availability", "kapandı", {"open": False}),
        ("text", "Lise diploması", {"text": "Lise diploması"}),
    ],
)
def test_short_form_becomes_a_value(kind, text, value):
    assert parse(kind, text, TARGET) == parse_value(kind, value)


@pytest.mark.parametrize(
    ("kind", "text"),
    [
        ("grade", "iki buçuk"),
        ("grade", "7"),
        ("language", "iyi İngilizce"),
        ("language", "TestDaF 4 4"),
        ("language", ""),
        ("ects", "yüz seksen"),
        ("subject_ects", "Kimya 30"),
        ("deadline", "15 Temmuz"),
        ("deadline", "31.06.2027"),
        ("deadline", "15.07.2027; yaz 15.01.2027"),
        ("uni_assist", "belki"),
        ("early_application", "evet belki"),
    ],
)
def test_unreadable_text_is_an_error_and_never_a_guess(kind, text):
    with pytest.raises(NotationError):
        parse(kind, text, TARGET)
