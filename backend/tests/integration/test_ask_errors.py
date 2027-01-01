import pytest
from langchain_core.exceptions import ModelAPIError, ModelRateLimitError

MINUTE = "Bir dakikalık soru hakkı doldu. 1 dakika sonra tekrar dene."
DAY = "Bugünkü ücretsiz soru hakkı doldu."
BUSY = "Model şu an cevap veremedi, yoğun olabilir. Biraz sonra tekrar dene."


class ProviderRateLimitError(ModelRateLimitError):
    """Providers raise their own subclass."""


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (ModelRateLimitError("gizli soru"), MINUTE),
        (ProviderRateLimitError("gizli soru 'retryDelay': '37s'"), MINUTE),
        (
            ProviderRateLimitError("gizli soru RequestsPerDay 'retryDelay': '32000s'"),
            f"{DAY} Yaklaşık 9 saat sonra yeniden açılır.",
        ),
        (ProviderRateLimitError("gizli soru RequestsPerDay"), f"{DAY} Yarın yeniden dene."),
        # A delay of seconds cannot be the end of a daily quota.
        (
            ProviderRateLimitError("gizli soru RequestsPerDay 'retryDelay': '20s'"),
            f"{DAY} Yarın yeniden dene.",
        ),
        (ModelAPIError("gizli soru"), BUSY),
        (TimeoutError("gizli soru"), BUSY),
    ],
)
def test_used_up_quotas_and_a_busy_model_are_told_apart(
    make_client, caplog, monkeypatch, error, message
):
    def fail(*_args):
        raise error

    monkeypatch.setattr("app.api.ask.ask", fail)
    response = make_client().post("/api/ask", json={"question": "gizli soru"})
    assert (response.status_code, response.json()) == (503, {"detail": message})
    assert type(error).__name__ in caplog.text
    for secret in ("gizli soru", "PerDay", "retryDelay"):
        assert secret not in caplog.text + response.text


DAILY = "'quotaId': 'RequestsPerDay'"


@pytest.mark.parametrize(
    ("language", "error", "message"),
    [
        ("tr", ModelRateLimitError(f"{DAILY} 'retryDelay': '3000s'"), f"{DAY} Yaklaşık 1 saat sonra yeniden açılır."),
        ("de", ModelRateLimitError("x"), "Das Kontingent für diese Minute ist aufgebraucht. Versuch es in 1 Minute noch einmal."),
        ("de", ModelRateLimitError(DAILY), "Das kostenlose Kontingent für heute ist aufgebraucht. Versuch es morgen noch einmal."),
        (
            "de",
            ModelRateLimitError(f"{DAILY} 'retryDelay': '3000s'"),
            "Das kostenlose Kontingent für heute ist aufgebraucht. In etwa 1 Stunde geht es weiter.",
        ),
        (
            "de",
            ModelRateLimitError(f"{DAILY} 'retryDelay': '32000s'"),
            "Das kostenlose Kontingent für heute ist aufgebraucht. In etwa 9 Stunden geht es weiter.",
        ),
        ("de", TimeoutError("x"), "Das Modell konnte gerade nicht antworten, vielleicht ist es überlastet. Versuch es gleich noch einmal."),
        ("en", ModelRateLimitError("x"), "The questions for this minute are used up. Try again in 1 minute."),
        ("en", ModelRateLimitError(DAILY), "Today's free questions are used up. Try again tomorrow."),
        (
            "en",
            ModelRateLimitError(f"{DAILY} 'retryDelay': '3000s'"),
            "Today's free questions are used up. They will be available again in about 1 hour.",
        ),
        (
            "en",
            ModelRateLimitError(f"{DAILY} 'retryDelay': '32000s'"),
            "Today's free questions are used up. They will be available again in about 9 hours.",
        ),
        ("en", TimeoutError("x"), "The model could not answer just now, it may be busy. Try again in a moment."),
    ],
)  # fmt: skip
def test_errors_are_explained_in_the_language_of_the_request(
    make_client, monkeypatch, language, error, message
):
    def fail(*_args):
        raise error

    monkeypatch.setattr("app.api.ask.ask", fail)
    response = make_client().post(
        "/api/ask", json={"question": "VPD?"}, headers={"Accept-Language": language}
    )
    assert (response.status_code, response.json()) == (503, {"detail": message})
