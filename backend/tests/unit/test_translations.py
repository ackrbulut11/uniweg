"""Every text the browser can receive has a German and an English translation."""

import ast
import re
from collections import Counter
from datetime import date

import pytest
import yaml
from builders import INTAKE, TAU_GRADE, TODAY, deadline, language, master, program, requirement, testdaf

from app.catalog import CONFIG_DIR, load_catalog
from app.domain import text
from app.domain.claims import unsupported
from app.domain.evidence import missing_from_quote
from app.domain.notation import NotationError, parse
from app.domain.ranking import rank
from app.domain.rules import evaluate
from app.domain.values import TextValue, parse_value
from app.evaluation.answer_key import read_answer_key
from app.language import LANGUAGES, translations, use_language
from app.settings import ROOT

TRANSLATED = [code for code in LANGUAGES if code != "tr"]


def code_texts() -> set[str]:
    """The literal first argument of every t(...)."""
    calls = [
        node
        for path in (ROOT / "backend" / "app").rglob("*.py")
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "t" and node.args
    ]
    first = [call.args[0] for call in calls]
    return {a.value for a in first if isinstance(a, ast.Constant) and isinstance(a.value, str)}


def label_texts() -> set[str]:
    catalog = load_catalog()
    return {
        *text.MONTHS,
        *catalog.subject_areas.values(),
        *catalog.study_fields.values(),
        *(system.label for system in catalog.grade_systems),
        *(degree.label for degree in catalog.degrees.values()),
        *(spec.label for degree in catalog.degrees.values() for spec in degree.fields),
    }


def _yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def data_texts() -> set[str]:
    """Notes and free-text values of the answer key and of the example programs."""
    given = []
    for degree, spec in load_catalog().degrees.items():
        kinds = {field.key: field.kind for field in spec.fields}
        answers = read_answer_key(ROOT / "data" / "answer_key" / f"{degree}.yaml", degree)
        for program_answers in answers.values():
            values = [a.value for a in program_answers.values() if a]
            given += [value.text for value in values if isinstance(value, TextValue)]
        for fields in _yaml(ROOT / "data" / "answer_key" / f"{degree}-evidence.yaml").values():
            for field, entry in fields.items():
                given.append(entry.get("note"))
                given.append(entry.get("value") if kinds[field] == "text" else None)
    for path in (ROOT / "data" / "examples").glob("*.yaml"):
        for entry in _yaml(path)["requirements"]:
            given += [entry.get("note"), (entry["value"] or {}).get("text")]
    return {item for item in given if item}


def numbers(sentence: str) -> Counter:
    return Counter(n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)*", sentence))


def placeholders(sentence: str) -> set[str]:
    return set(re.findall(r"{(\w+)}", sentence))


@pytest.mark.parametrize("chosen", TRANSLATED)
class TestFiles:
    def test_nothing_is_missing(self, chosen):
        wanted = code_texts() | label_texts() | data_texts()
        assert sorted(wanted - translations(chosen).keys()) == []

    def test_nothing_is_left_over(self, chosen):
        used = code_texts() | label_texts() | data_texts()
        assert sorted(translations(chosen).keys() - used) == []

    def test_no_text_is_translated_twice(self, chosen):
        path = CONFIG_DIR / "translations" / f"{chosen}.yaml"
        keys = Counter(key.value for key, _ in yaml.compose(path.read_text(encoding="utf-8")).value)
        assert [key for key, count in keys.items() if count > 1] == []

    def test_placeholders_are_the_same(self, chosen):
        differing = {k: v for k, v in translations(chosen).items() if placeholders(k) != placeholders(v)}
        assert differing == {}

    def test_numbers_are_the_same(self, chosen):
        differing = {k: v for k, v in translations(chosen).items() if numbers(k) != numbers(v)}
        assert differing == {}


def reason(chosen, req, profile):
    with use_language(chosen):
        return evaluate(req, profile, TODAY, INTAKE).reason


def described(chosen, kind, value):
    with use_language(chosen):
        return text.describe(kind, parse_value(kind, value))


@pytest.mark.parametrize(
    ("chosen", "expected"),
    [
        ("tr", "15 Temmuz 2027 (2027/28 kış dönemi) (kaynakta yıl yazmıyor)"),
        ("de", "15. Juli 2027 (Wintersemester 2027/28) (in der Quelle steht kein Jahr)"),
        ("en", "15 July 2027 (winter semester 2027/28) (the source does not state a year)"),
    ],
)
def test_deadline_as_a_value(chosen, expected):
    value = deadline("2027-07-15", year_stated=False).value
    assert described(chosen, "deadline", value.model_dump()) == expected


@pytest.mark.parametrize(
    ("chosen", "expected"),
    [
        ("tr", "AB dışı: 31 Mayıs 2027, AB vatandaşları: 15 Temmuz 2027 (2027 yaz dönemi)"),
        ("de", "Nicht-EU: 31. Mai 2027, EU-Staatsangehörige: 15. Juli 2027 (Sommersemester 2027)"),
        ("en", "Non-EU: 31 May 2027, EU citizens: 15 July 2027 (summer semester 2027)"),
    ],
)
def test_deadline_for_two_groups(chosen, expected):
    entries = [
        {"audience": "non_eu", "date": "2027-05-31"},
        {"audience": "eu", "date": "2027-07-15"},
    ]
    value = {"type": "fixed", "intake": "2027-summer", "entries": entries}
    assert described(chosen, "deadline", value) == expected


@pytest.mark.parametrize(
    ("chosen", "expected"),
    [
        ("tr", "Başvuru 1 Aralık 2026 tarihinde açıldı."),
        ("de", "Die Bewerbungsphase hat am 1. Dezember 2026 begonnen."),
        ("en", "Applications opened on 1 December 2026."),
    ],
)
def test_past_start_does_not_promise_that_it_is_still_open(chosen, expected):
    value = deadline("2026-12-01").value.model_dump()
    assert reason(chosen, requirement("application_start", "start_date", value), master()) == expected


@pytest.mark.parametrize(
    ("chosen", "expected"),
    [
        ("tr", "Tahmini Alman notun 2,43, sınır 2,5."),
        ("de", "Deine geschätzte deutsche Note ist 2,43, die Grenze ist 2,5."),
        ("en", "Your estimated German grade is 2.43, the limit is 2.5."),
    ],
)
def test_grade(chosen, expected):
    limit = requirement("min_grade", "grade", {"max_grade": "2.5"})
    assert reason(chosen, limit, master(grade=TAU_GRADE)) == expected


@pytest.mark.parametrize(
    ("chosen", "expected"),
    [
        (
            "tr",
            "TestDaF (okuma 4, dinleme 3, yazma 4, konuşma 3) yetmiyor; "
            "istenen: TestDaF (okuma 4, dinleme 4, yazma 4, konuşma 4) veya DSH-2.",
        ),
        (
            "de",
            "TestDaF (Lesen 4, Hören 3, Schreiben 4, Sprechen 3) reicht nicht; "
            "verlangt wird: TestDaF (Lesen 4, Hören 4, Schreiben 4, Sprechen 4) oder DSH-2.",
        ),
        (
            "en",
            "TestDaF (reading 4, listening 3, writing 4, speaking 3) is not enough; "
            "required: TestDaF (reading 4, listening 4, writing 4, speaking 4) or DSH-2.",
        ),
    ],
)
def test_language_certificate(chosen, expected):
    german = language("german", testdaf(4, 4, 4, 4), {"test": "dsh", "level": 2})
    assert reason(chosen, german, master(german=testdaf(4, 3, 4, 3))) == expected


@pytest.mark.parametrize(
    ("chosen", "amount"), [("tr", "Dönem başına 1500 €"), ("de", "1500 € pro Semester"), ("en", "€1500 per semester")]
)
def test_money(chosen, amount):
    assert described(chosen, "tuition", {"charged": True, "eur_per_semester": "1500"}) == amount


@pytest.mark.parametrize(
    ("chosen", "label", "why"),
    [
        ("tr", "Almanca", "Gerekmiyor, alternatif şart tutuyor: İngilizce."),
        ("de", "Deutsch", "Nicht nötig, die Alternative passt: Englisch."),
        ("en", "German", "Not needed, the alternative fits: English."),
    ],
)
def test_or_group_in_a_ranking(chosen, label, why):
    options = {"alternative_group": "language"}
    both = program(
        language("german", {"test": "dsh", "level": 2}, label="Almanca", **options),
        language("english", {"test": "cefr", "level": "B2"}, label="İngilizce", **options),
    )
    with use_language(chosen):
        [result] = rank([both], master(english={"test": "cefr", "level": "C1"}), TODAY, INTAKE)
    assert result.status == "met"
    assert (result.checks[0].label, result.checks[0].reason) == (label, why)


@pytest.mark.parametrize(
    ("chosen", "expected"),
    [
        ("tr", "Son başvuru tarihi: Son başvuru tarihi geçti: 1 Mart 2026 (ve aynı durumda 1 şart daha)."),
        (
            "de",
            "Bewerbungsfrist: Die Bewerbungsfrist ist abgelaufen: 1. März 2026 "
            "(weitere Voraussetzungen mit gleichem Status: 1).",
        ),
        (
            "en",
            "Application deadline: The application deadline has passed: 1 March 2026 "
            "(other requirements with the same status: 1).",
        ),
    ],
)
def test_whole_ranking_result(chosen, expected):
    closed = requirement("availability", "availability", {"open": False}, label="Programın durumu")
    past = deadline("2026-03-01", label="Son başvuru tarihi")
    with use_language(chosen):
        [result] = rank([program(past, closed)], master(), TODAY, INTAKE)
    assert result.status == "eliminated"
    assert result.reason == expected


NOTE = "Aynı başvuruda sınav tekrarlanamıyor."
VALUE = "1 veya 2 puan alanlara 10-15 dakikalık İngilizce çevrim içi görüşme."


def test_notes_and_free_text_are_translated_and_unknown_ones_stay_turkish():
    exam = requirement("extra_exam", "text", {"text": VALUE}, note=NOTE)
    unclear = requirement("min_grade", "grade", ambiguous=True, note="Modelin yazdığı yeni not.")
    with use_language("en"):
        [result] = rank([program(exam, unclear)], master(), TODAY, INTAKE)
    known, unknown = result.checks
    assert known.note == "The exam cannot be repeated within the same application."
    assert known.value_text == "10-15 minute online interview in English for applicants with 1 or 2 points."
    assert unknown.note == unknown.reason == "Modelin yazdığı yeni not."


@pytest.mark.parametrize(
    ("chosen", "message"),
    [
        ("tr", "“çok” anlaşılmadı. Örnek: 180"),
        ("de", "„çok“ wurde nicht verstanden. Beispiel: 180"),
        ("en", "“çok” was not understood. Example: 180"),
    ],
)
def test_error_for_a_typed_value(chosen, message):
    with use_language(chosen), pytest.raises(NotationError) as error:
        parse("ects", "çok", INTAKE)
    assert str(error.value) == message


@pytest.mark.parametrize("chosen", LANGUAGES)
def test_checks_of_quotes_and_claims_do_not_depend_on_the_language(chosen):
    """A request in German must accept and refuse exactly the same values."""
    grade = parse_value("grade", {"max_grade": "2.5"})
    day = deadline("2027-07-15").value
    with use_language(chosen):
        assert missing_from_quote(grade, "Note 2,5 oder besser") == []
        assert missing_from_quote(day, "bis 15. Juli 2027") == []
        assert missing_from_quote(day, "son gün 15 Temmuz 2027") == []
        assert len(missing_from_quote(grade, "Note 2,7 oder besser")) == 1
        assert len(missing_from_quote(day, "bis 15. Juni 2027")) == 1
        assert unsupported("Son gün 15 Temmuz 2027.", "Deadline: 15 July 2027") == []
        assert unsupported("Son gün 15 Haziran 2027.", "Deadline: 15 July 2027") == ["Haziran"]


def test_number_uses_the_decimal_sign_of_the_language():
    signs = {}
    for chosen in LANGUAGES:
        with use_language(chosen):
            signs[chosen] = text.number(parse_value("grade", {"max_grade": "2.50"}).max_grade)
    assert signs == {"de": "2,5", "en": "2.5", "tr": "2,5"}


def test_every_month_has_a_name():
    with use_language("de"):
        days = [text.day(date(2027, month, 1)) for month in range(1, 13)]
    assert days[2] == "1. März 2027"
    assert len(set(days)) == 12
