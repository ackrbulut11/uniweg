import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.language import LanguageMiddleware, choose, language, t, use_language


def test_turkish_is_the_language_of_the_code():
    assert language() == "tr"
    assert t("Diploman var.") == "Diploman var."


def test_translates_and_fills_in_the_values():
    with use_language("de"):
        assert t("{own} AKTS'n var, en az {needed} isteniyor.", own=170, needed=180) == (
            "Du hast 170 ECTS, verlangt werden mindestens 180."
        )
    assert language() == "tr"


def test_a_text_without_translation_stays_turkish():
    with use_language("en"):
        assert t("Böyle bir metin yok.") == "Böyle bir metin yok."


def test_braces_in_a_text_without_values_are_harmless():
    assert t("{ve} böyle") == "{ve} böyle"


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("de", "de"),
        ("en-GB,en;q=0.9,de;q=0.8", "en"),
        ("TR", "tr"),
        ("fr-FR,fr;q=0.9,en;q=0.5", "en"),
        ("fr", "de"),
        ("", "tr"),
    ],
)
def test_reads_the_header(header, expected):
    assert choose(header) == expected


def test_a_request_gets_its_own_language():
    app = FastAPI()
    app.add_middleware(LanguageMiddleware)

    @app.get("/")
    def read() -> str:  # not async: runs in a thread, like our endpoints
        return language()

    client = TestClient(app)
    assert client.get("/", headers={"Accept-Language": "en"}).json() == "en"
    assert client.get("/", headers={"Accept-Language": "de"}).json() == "de"
    assert language() == "tr"
