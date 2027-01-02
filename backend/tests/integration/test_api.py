import logging
from datetime import date

import pytest

from app.api.dependencies import get_today

TAU_MASTER = {
    "degree_level": "master",
    "grade": {"value": 3.05, "best": 4, "passing": 2},
    "total_ects": 240,
    "subject_ects": {"mathematics": 36, "computer_science": 98},
    "degree_completed": False,
    "current_ects": 200,
    "english": {"test": "toefl_ibt_120", "total": 80},
    "german": {"test": "testdaf", "reading": 4, "listening": 3, "writing": 4, "speaking": 3},
    "is_eu_citizen": False,
    "max_tuition": 0,
    "study_areas": ["computer_engineering"],
}
ALL_FOURS = {"test": "testdaf", "reading": 4, "listening": 4, "writing": 4, "speaking": 4}


@pytest.fixture
def api(make_client):
    client = make_client()
    client.app.dependency_overrides[get_today] = lambda: date(2027, 1, 15)
    return client


def rank(api, **overrides):
    response = api.post("/api/rank", json={"profile": TAU_MASTER | overrides})
    assert response.status_code == 200, response.text
    return {p["program_id"]: p for p in response.json()["programs"]}


# --- Ranking


def test_example_programs_are_ranked_for_a_tau_student(api):
    result = rank(api)
    assert list(result) == ["ornek-a-ki", "ornek-b-informatik"]
    assert result["ornek-a-ki"]["status"] == "met"
    assert result["ornek-a-ki"]["deadline"] == {"date": "2027-05-31", "is_estimate": False}
    assert result["ornek-b-informatik"]["status"] == "eliminated"
    assert result["ornek-b-informatik"]["deadline"]["is_estimate"] is True


def test_every_stated_value_carries_quote_link_and_date(api):
    for program in rank(api).values():
        for check in program["checks"]:
            if check["value_text"] not in ("Kaynakta yok", "Henüz girilmedi"):
                assert check["evidence"]["quote"]
                assert check["evidence"]["url"].startswith("https://")
                assert check["evidence"]["checked_at"]


def test_withdrawing_an_approval_removes_the_match(api):
    item = next(i for i in api.get("/api/review").json() if i["program_id"] == "ornek-a-ki")
    url = f"/api/review/{item['requirement_id']}"
    assert api.post(url, json={"review_status": "pending"}).status_code == 204
    assert rank(api)["ornek-a-ki"]["status"] == "unclear"


def test_testdaf_goal_opens_the_program_with_a_german_requirement(api):
    profile = TAU_MASTER | {"max_tuition": None, "degree_completed": True, "english": None}
    body = {"profile": profile, "testdaf": ALL_FOURS}
    changes = api.post("/api/rank/testdaf", json=body).json()["changes"]
    # B still has a past deadline and unapproved values, so it becomes unclear, not met.
    assert [(c["program_id"], c["before"], c["after"]) for c in changes] == [
        ("ornek-b-informatik", "missing", "unclear")
    ]


def test_degree_without_programs_gives_an_empty_list(api):
    response = api.post("/api/rank", json={"profile": {"degree_level": "doctorate"}})
    assert response.json()["programs"] == []
    counts = {d["key"]: d["program_count"] for d in api.get("/api/catalog").json()["degrees"]}
    assert counts == {"bachelor": 0, "master": 2, "doctorate": 0}


def test_catalog_places_the_universities_on_the_map(api):
    catalog = api.get("/api/catalog").json()
    city = catalog["university_cities"]["Universität Würzburg"]
    assert catalog["cities"][city] == {"lat": 49.79, "lon": 9.95}


def test_profile_is_neither_logged_nor_stored(api, conn, caplog):
    caplog.set_level(logging.DEBUG)
    marker = 417  # a number that occurs nowhere else
    rank(api, total_ects=marker)
    api.post("/api/rank", json={"profile": TAU_MASTER | {"total_ects": marker, "name": "Ada"}})
    assert str(marker) not in caplog.text
    assert "Ada" not in caplog.text
    tables = conn.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'").fetchall()
    assert {t["tablename"] for t in tables} == {
        "programs", "sources", "source_versions", "requirements", "chunks", "schema_migrations",
        "snapshots",
    }  # fmt: skip


def test_a_negative_fee_limit_is_refused(api):
    response = api.post("/api/rank", json={"profile": TAU_MASTER | {"max_tuition": -1}})
    assert response.status_code == 422


# --- Review screen


@pytest.mark.parametrize(
    "remote",
    [
        {"client": ("192.168.1.20", 50000)},
        {"base_url": "http://192.168.1.10:5173"},
        {"base_url": "http://localhost.evil.example"},
    ],
)
def test_review_is_refused_from_elsewhere(make_client, remote):
    assert make_client(**remote).get("/api/review").status_code == 403


@pytest.mark.parametrize(
    "headers", [{"origin": "https://evil.example"}, {"x-forwarded-for": "192.168.1.20"}]
)
def test_review_is_refused_for_foreign_origin_or_forwarded_address(api, headers):
    assert api.get("/api/review", headers=headers).status_code == 403


def test_review_works_through_the_local_proxy(api):
    headers = {"origin": "http://localhost:5173", "x-forwarded-for": "127.0.0.1"}
    assert api.get("/api/review", headers=headers).status_code == 200


def test_review_shows_the_other_side_of_an_or_group(api):
    items = [i for i in api.get("/api/review").json() if i["program_id"] == "ornek-b-informatik"]
    assert {i["label"]: i["alternatives"] for i in items if i["alternatives"]} == {
        "Almanca": ["İngilizce"],
        "İngilizce": ["Almanca"],
    }


def test_unknown_requirement_is_not_found(api):
    assert api.post("/api/review/999999", json={"review_status": "approved"}).status_code == 404


# --- Questions


def test_answer_names_its_source(make_client):
    body = make_client("180 AKTS gerekir. [1]").post("/api/ask", json={"question": "AKTS?"}).json()
    assert body["found"] is True
    assert body["fake_model"] is True
    assert [p["number"] for p in body["passages"] if p["cited"]] == [1]
    assert all(p["is_example"] and p["url"] for p in body["passages"])
    assert all({"heading", "page"} <= p.keys() for p in body["passages"])


@pytest.mark.parametrize("answer", ["BULUNAMADI", "Kaynaksız iddia.", "Olmayan kaynak. [9]"])
def test_answer_without_a_valid_source_is_not_shown(make_client, answer):
    body = make_client(answer).post("/api/ask", json={"question": "Burs var mı?"}).json()
    assert body["found"] is False
    assert body["answer"] is None


def test_approved_table_comes_before_the_pages(make_client):
    client = make_client("Son gün 31 Mayıs 2027. [1]")
    question = {"question": "Son başvuru ne zaman?"}
    body = client.post("/api/ask", json=question).json()
    assert body["answer"] == "Son gün 31 Mayıs 2027. [1]"
    first = body["passages"][0]
    assert (first["heading"], first["university"]) == ("Son başvuru tarihi", "ÖRNEK Üniversitesi A")
    assert "31 Mayıs 2027" in first["value_text"]
    assert "31. Mai 2027" in first["content"]
    assert first["url"].startswith("https://") and first["cited"]


def test_only_approved_values_count_as_the_table(make_client):
    body = make_client().post("/api/ask", json={"question": "Kaç AKTS gerekir?"}).json()
    table = [(p["university"], p["heading"]) for p in body["passages"] if p["value_text"]]
    # B's total is pending and its subjects are open to interpretation.
    assert table == [
        ("ÖRNEK Üniversitesi A", "Toplam AKTS"),
        ("ÖRNEK Üniversitesi A", "Alan bazlı AKTS"),
    ]


def test_either_or_requirement_names_the_other_option(make_client):
    body = make_client().post("/api/ask", json={"question": "Almanca şart mı?"}).json()
    [german] = [p["value_text"] for p in body["passages"] if p["value_text"] and "DSH" in p["value_text"]]
    assert "bunun yerine şu da yeter: İngilizce: C1 belgesi" in german


def test_wrong_number_is_removed_from_the_answer(make_client):
    client = make_client("Son gün 31 Mayıs 2027. [1]\nSon gün 30 Haziran 2027. [1]")
    body = client.post("/api/ask", json={"question": "Son başvuru ne zaman?"}).json()
    assert body["answer"] == "Son gün 31 Mayıs 2027. [1]"
    assert body["removed_claims"] == 1


def test_page_that_contradicts_the_approved_table_is_named(make_client, conn):
    client = make_client("Ücretsiz. [1]")
    conn.execute(
        """UPDATE chunks SET content = 'Die Studiengebühren betragen 900 Euro.'
           WHERE content LIKE 'Studiengebühren werden nicht erhoben%'"""
    )
    body = client.post("/api/ask", json={"question": "Ücret ne kadar?"}).json()
    [conflict] = [c for c in body["conflicts"] if "ÖRNEK Üniversitesi A" in c["program"]]
    assert conflict["approved"] == "Ücretsiz"
    assert conflict["sentence"] == "Die Studiengebühren betragen 900 Euro."
    assert body["passages"][conflict["passage"] - 1]["content"] == conflict["sentence"]


def test_failing_model_gives_a_clear_error_without_the_question(make_client, caplog, monkeypatch):
    def fail(*_args):
        raise RuntimeError("quota exceeded for: gizli soru")

    monkeypatch.setattr("app.api.ask.ask", fail)
    response = make_client().post("/api/ask", json={"question": "gizli soru"})
    assert response.status_code == 503
    assert "gizli soru" not in caplog.text + response.text


CORRECTION = "/api/review/ornek-a-ki/total_ects/correction"


def test_correction_from_the_review_page(api):
    body = {"value": "180", "quote": "mit mindestens 180 ECTS-Punkten"}
    assert api.post(CORRECTION, json=body).status_code == 204
    items = api.get("/api/review").json()
    [item] = [i for i in items if (i["program_id"], i["field"]) == ("ornek-a-ki", "total_ects")]
    assert (item["value_text"], item["review_status"]) == ("En az 180 AKTS", "approved")
    assert item["hint"]


@pytest.mark.parametrize(
    ("value", "absent"), [("kaynakta yok", True), ("yoruma açık", False), ("180", False)]
)
def test_review_says_whether_the_source_is_silent(api, value, absent):
    """Its own field: the text of the value depends on the language."""
    body = {"value": value, "quote": "mit mindestens 180 ECTS-Punkten"}
    assert api.post(CORRECTION, json=body).status_code == 204
    items = api.get("/api/review", headers={"Accept-Language": "de"}).json()
    [item] = [i for i in items if (i["program_id"], i["field"]) == ("ornek-a-ki", "total_ects")]
    assert item["is_absent"] is absent


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"value": "çok", "quote": "mit mindestens 180 ECTS-Punkten"}, "anlaşılmadı"),
        ({"value": "180", "quote": "180 Punkte sind nötig"}, "harfi harfine"),
        ({"value": "180", "quote": None}, "harfi harfine"),
    ],
)
def test_correction_without_proof_is_refused(api, body, message):
    response = api.post(CORRECTION, json=body)
    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_correction_is_refused_from_elsewhere(make_client):
    client = make_client(client=("192.168.1.5", 50000))
    assert client.post(CORRECTION, json={"value": "180", "quote": "x"}).status_code == 403


def test_a_score_limit_is_answered_from_the_table_without_the_model(make_client, monkeypatch):
    def fail(*_):
        raise AssertionError("the model was asked")

    monkeypatch.setattr("app.api.ask.ask", fail)
    question = {"question": "9 IELTS ve altı isteyen bölümler neler?"}
    response = make_client().post("/api/ask", json=question)
    assert response.status_code == 200
    body = response.json()
    assert body["found"] and not body["fake_model"]
    assert body["answer"].startswith("En fazla 9 puan IELTS isteyen programlar")
    assert all(passage["cited"] for passage in body["passages"])
