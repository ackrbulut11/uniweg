"""The API answers in the language of the Accept-Language header."""

from datetime import date

import pytest
from test_api import CORRECTION, TAU_MASTER

from app.api.dependencies import get_today


@pytest.fixture
def api(make_client):
    client = make_client()
    client.app.dependency_overrides[get_today] = lambda: date(2027, 1, 15)
    return client


@pytest.mark.parametrize(
    ("header", "intake", "doctorate", "area", "field", "system"),
    [
        ("de", "Wintersemester 2027/28", "Promotion", "Mathematik", "Maschinenbau", "Deutsches System"),
        ("en", "winter semester 2027/28", "Doctorate", "Mathematics", "Mechanical engineering", "German scale"),
        ("tr", "2027/28 kış dönemi", "Doktora", "Matematik", "Makine mühendisliği", "Alman sistemi"),
    ],
)  # fmt: skip
def test_catalog(api, header, intake, doctorate, area, field, system):
    catalog = api.get("/api/catalog", headers={"Accept-Language": header}).json()
    assert catalog["intake_label"] == intake
    assert {d["key"]: d["label"] for d in catalog["degrees"]}["doctorate"] == doctorate
    assert catalog["subject_areas"]["mathematics"] == area
    assert catalog["study_fields"]["mechanical_engineering"] == field
    assert {s["id"]: s["label"] for s in catalog["grade_systems"]}["de"] == system


def rank(api, header):
    body = {"profile": TAU_MASTER}
    response = api.post("/api/rank", json=body, headers={"Accept-Language": header})
    assert response.status_code == 200, response.text
    return {p["program_id"]: p for p in response.json()["programs"]}


@pytest.mark.parametrize(
    ("header", "met", "label", "value", "reason"),
    [
        (
            "de",
            "Alle geprüften Voraussetzungen passen.",
            "Bewerbungsfrist",
            "Nicht-EU: 31. Mai 2027, EU-Staatsangehörige: 15. Juli 2027 (Wintersemester 2027/28)",
            "Die Bewerbungsfrist endet am 31. Mai 2027.",
        ),
        (
            "en",
            "All approved requirements fit.",
            "Application deadline",
            "Non-EU: 31 May 2027, EU citizens: 15 July 2027 (winter semester 2027/28)",
            "The application deadline is 31 May 2027.",
        ),
        (
            "tr",
            "Onaylı şartların hepsi tutuyor.",
            "Son başvuru tarihi",
            "AB dışı: 31 Mayıs 2027, AB vatandaşları: 15 Temmuz 2027 (2027/28 kış dönemi)",
            "Son başvuru 31 Mayıs 2027.",
        ),
    ],
)
def test_rank(api, header, met, label, value, reason):
    result = rank(api, header)["ornek-a-ki"]
    assert result["reason"] == met
    [check] = [c for c in result["checks"] if c["field"] == "application_deadline"]
    assert (check["label"], check["value_text"], check["reason"]) == (label, value, reason)
    assert "31. Mai 2027" in check["evidence"]["quote"]  # quotes stay as they are


def test_one_request_does_not_change_the_language_of_the_next(api):
    def decisions(result):
        return [(p, r["status"], [c["status"] for c in r["checks"]]) for p, r in result.items()]

    german, turkish = rank(api, "de"), rank(api, "tr")
    assert decisions(german) == decisions(turkish)
    assert turkish["ornek-a-ki"]["reason"] == "Onaylı şartların hepsi tutuyor."


def test_note_of_a_program(api):
    def note(header):
        checks = rank(api, header)["ornek-b-informatik"]["checks"]
        return next(c["note"] for c in checks if c["field"] == "subject_ects")

    assert note("en") == 'The source asks for "knowledge at an appropriate level" but gives no number of ECTS.'
    assert note("tr") == 'Kaynak "uygun düzeyde bilgi" istiyor ama AKTS sayısı vermiyor.'


def test_review_page(api):
    items = api.get("/api/review", headers={"Accept-Language": "de"}).json()
    by_field = {i["field"]: i for i in items if i["program_id"] == "ornek-b-informatik"}
    german = by_field["german"]
    assert (german["label"], german["alternatives"]) == ("Deutsch", ["Englisch"])
    assert by_field["subject_ects"]["note"].startswith("Die Quelle verlangt")
    # What a reviewer types is the same in every language.
    assert german["hint"].endswith("gerekmiyor | kaynakta yok | yoruma açık")


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"value": "180", "quote": "180 Punkte"}, "Das Zitat steht nicht Wort für Wort in den Quellen dieses Programms."),
        ({"value": "180", "quote": "einer Gesamtnote von mindestens 2,5"}, "Im Zitat fehlt: 180."),
    ],
)  # fmt: skip
def test_errors_of_the_review_page(api, body, message):
    response = api.post(CORRECTION, json=body, headers={"Accept-Language": "de"})
    assert (response.status_code, response.json()["detail"]) == (422, message)


def test_refusal_from_elsewhere(make_client):
    client = make_client(client=("192.168.1.20", 50000))
    response = client.get("/api/review", headers={"Accept-Language": "en"})
    assert (response.status_code, response.json()["detail"]) == (
        403,
        "The review page opens only on this computer.",
    )
