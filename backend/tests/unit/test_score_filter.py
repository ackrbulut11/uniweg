from decimal import Decimal

import pytest

from app import queries
from app.language import use_language
from app.rag.score_filter import ScoreLimit, answer_by_score, read_limit


@pytest.mark.parametrize(
    ("question", "test", "sign", "score"),
    [
        ("6.5 ielts altındaki bölümler neler", "ielts", "<", "6.5"),
        ("IELTS 6,5'in altında isteyen programlar", "ielts", "<", "6.5"),
        ("Hangi bölümler 6.5'ten düşük IELTS istiyor?", "ielts", "<", "6.5"),
        ("IELTS puanı 7'den az olan üniversiteler", "ielts", "<", "7"),
        ("IELTS 6.5 ve altı isteyen bölümler", "ielts", "<=", "6.5"),
        ("En fazla 6 IELTS isteyen bölümler", "ielts", "<=", "6"),
        ("Hangi programlar IELTS 6.5'e kadar istiyor?", "ielts", "<=", "6.5"),
        ("IELTS 6.5 üstü isteyen bölümler", "ielts", ">", "6.5"),
        ("En az IELTS 7 isteyen bölümler", "ielts", ">=", "7"),
        ("TOEFL 80 puanın altında isteyen bölümler", "toefl_ibt_120", "<", "80"),
        ("TOEFL 4.5 altı isteyen bölümler", "toefl_ibt_6", "<", "4.5"),
        ("Welche Studiengänge verlangen weniger als IELTS 6,5?", "ielts", "<", "6.5"),
        ("Welche Programme verlangen IELTS 6,5 oder weniger?", "ielts", "<=", "6.5"),
        ("Which programs accept IELTS below 6.5?", "ielts", "<", "6.5"),
        ("Which programs require at most 90 points in TOEFL?", "toefl_ibt_120", "<=", "90"),
    ],
)
def test_limit_in_a_question(question, test, sign, score):
    assert read_limit(question) == ScoreLimit(test, sign, Decimal(score))


@pytest.mark.parametrize(
    "question",
    [
        "Würzburg KI için IELTS 6.5'in altı olur mu, hangi program?",  # a named university
        "IELTS en az 6.5 mi olmalı?",  # no list of programs
        "Hangi bölümler IELTS istiyor?",  # no number
        "IELTS 6 ile 6.5 altı isteyen bölümler",  # two numbers
        "IELTS veya TOEFL 80 altı isteyen bölümler",  # two tests
        "IELTS 6.5 altında olmayan bölümler",  # negated
        "IELTS 6.5 altı isteyen ücretsiz bölümler",  # another requirement
        "IELTS 65 altı isteyen bölümler",  # no such score
        "180 AKTS altı isteyen bölümler",
    ],
)
def test_other_questions_go_the_normal_way(question):
    assert read_limit(question) is None


def test_degree_in_a_question():
    assert read_limit("IELTS 6.5 altı isteyen yüksek lisans programları").degree == "master"
    assert read_limit("IELTS 6.5 altı isteyen lisans programları").degree == "bachelor"
    assert read_limit("IELTS 6.5 altı isteyen doktora programları").degree == "doctorate"


def _program(name, degree="master"):
    return {"program_id": name, "university": f"Uni {name}", "program": "KI", "degree_level": degree}


def _english(name, *accepted, status="approved", required=True, **other):
    return {
        **_program(name),
        "field": "english",
        "value": {"required": required, "accepted": list(accepted)},
        "quote": f"Quote {name}",
        "url": "https://x.de",
        "is_example": False,
        "checked_at": "2027-01-01T00:00:00Z",
        "ambiguous": False,
        "review_status": status,
        "alternative_group": None,
    } | other


def _ielts(score):
    return {"test": "ielts", "overall": score}


@pytest.fixture
def table(monkeypatch):
    def fill(*rows, without_rows=()):
        programs = [_program(row["program_id"]) for row in rows] + [_program(n) for n in without_rows]
        monkeypatch.setattr(
            queries, "list_shown_programs",
            lambda _, degree: [p for p in programs if p["degree_level"] == degree],
        )
        monkeypatch.setattr(queries, "list_shown_requirements", lambda _: list(rows))

    return fill


QUESTION = "6.5 ielts altındaki bölümler neler"


def test_only_lower_approved_scores_are_listed(table):
    table(
        _english("A", _ielts("6.0")),
        _english("B", _ielts("6.5")),
        _english("C", _ielts("7.0")),
        _english("D", {"test": "cefr", "level": "B2"}, _ielts("3.5")),
        _english("E", {"test": "cefr", "level": "C1"}),
        _english("F", _ielts("5.0"), status="pending"),
        _english("G", required=False),
        without_rows=["H"],
    )
    answer = answer_by_score(None, QUESTION)
    assert answer.answer.splitlines() == [
        "6,5 puanın altında IELTS isteyen programlar:",
        "Uni D, KI: 3,5 [1]",
        "Uni A, KI: 6 [2]",
        "İngilizce belgesi istemeyenler: Uni G, KI.",
        "Onaylı IELTS puanı olmadığı için listeye katılmayan program sayısı: 3 "
        "(Uni E, KI; Uni F, KI; Uni H, KI).",
    ]
    assert [(p.number, p.content, p.cited) for p in answer.passages] == [
        (1, "Quote D", True),
        (2, "Quote A", True),
    ]


def test_without_approved_scores_it_says_so(table):
    table(*(_english(name, _ielts("6.0"), status="pending") for name in "ABCDEF"))
    answer = answer_by_score(None, QUESTION)
    assert answer.answer.splitlines() == [
        "6,5 puanın altında IELTS isteyen programlar: onaylı değerler arasında yok.",
        "Onaylı IELTS puanı olmadığı için listeye katılmayan program sayısı: 6.",
    ]
    assert answer.passages == []


def test_answer_in_the_language_of_the_request(table):
    table(_english("A", _ielts("6.0")))
    with use_language("en"):
        answer = answer_by_score(None, "Which programs accept IELTS below 6.5?")
    assert answer.answer == "Programs that require IELTS scores below 6.5:\nUni A, KI: 6 [1]"


def test_another_question_is_left_to_the_search():
    assert answer_by_score(None, "VPD nedir?") is None
