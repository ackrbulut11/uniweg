"""The real Google client against a server on this computer: what a cut off, blocked or
refused answer looks like is decided by the library, so a fake model would prove nothing."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest
from langchain.chat_models import init_chat_model
from langchain_core.exceptions import ModelRateLimitError
from pydantic import BaseModel

from app.rag import llm
from app.rag.ask import ask
from app.rag.llm import (
    Quota,
    UnusableReply,
    complete_reply,
    read_quota,
    structured_output,
    wait_for_quota,
)
from app.settings import Settings


class Filled(BaseModel):
    numbers: list[int] | None = None


class Google:
    """Gives the same reply to every request and counts the requests."""

    def __init__(self):
        self.status, self.body, self.requests = 200, {}, 0

    def says(self, text, finish="STOP"):
        content = {"role": "model", "parts": [{"text": text}]}
        self.status, self.body = 200, {"candidates": [{"content": content, "finishReason": finish}]}

    def refuses(self, delay=None, quota="GenerateRequestsPerMinutePerProjectPerModel-FreeTier"):
        details = [{"violations": [{"quotaId": quota}]}]
        if delay:
            details.append({"retryDelay": delay})
        error = {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}
        self.status, self.body = 429, {"error": error | {"details": details}}


@pytest.fixture
def google(monkeypatch):
    fake = Google()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["content-length"]))
            fake.requests += 1
            body = json.dumps(fake.body).encode()
            self.send_response(fake.status)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    # max_retries=1: without the short pauses of the Google client, which take real seconds.
    changes = {"base_url": url, "max_retries": 1}
    monkeypatch.setattr(llm, "init_chat_model", lambda *a, **k: init_chat_model(*a, **k | changes))
    yield fake
    server.shutdown()
    server.server_close()


@pytest.fixture
def chat(google):
    settings = Settings(
        _env_file=None, postgres_user="u", postgres_password="p", postgres_db="d", llm_api_key="k"
    )
    return llm.load_chat_model(settings)


@pytest.fixture
def waits(monkeypatch):
    """The pauses between two tries, without waiting."""
    seconds = []
    monkeypatch.setattr(llm, "sleep", seconds.append)
    return seconds


def test_complete_answer_passes(google, chat):
    google.says("Merhaba [1]")
    assert complete_reply(chat.model.invoke("?")).text == "Merhaba [1]"
    google.says('{"numbers": [1, 2]}')
    assert structured_output(chat.model, Filled).invoke("?").numbers == [1, 2]


def test_cut_off_json_is_an_error_and_not_half_an_answer(google, chat):
    google.says('{"numbers": [1, 2', finish="MAX_TOKENS")
    with pytest.raises(UnusableReply, match="length"):
        structured_output(chat.model, Filled).invoke("?")


def test_answer_that_does_not_fit_the_schema_is_an_error(google, chat):
    google.says("Sorry, no.")
    with pytest.raises(ValueError):
        structured_output(chat.model, Filled).invoke("?")


@pytest.mark.parametrize("finish", ["SAFETY", "RECITATION", "MAX_TOKENS", "STOP"])
def test_empty_answer_is_an_error_and_not_a_bulamadim(google, chat, finish, fake_retriever):
    google.says("", finish)
    with pytest.raises(UnusableReply):
        ask("Son gün?", fake_retriever, chat, lambda _: [])


def test_blocked_question_is_an_error(google, chat, fake_retriever):
    google.body = {"promptFeedback": {"blockReason": "OTHER"}}
    with pytest.raises(UnusableReply):
        ask("Son gün?", fake_retriever, chat, lambda _: [])


@pytest.fixture
def fake_retriever():
    from langchain_core.documents import Document
    from langchain_core.runnables import RunnableLambda

    metadata = {"university": "A", "program": "KI", "heading": "", "page": None}
    return RunnableLambda(lambda _: [Document("Frist: 15. Juli", metadata=metadata)])


def test_full_quota_waits_as_long_as_the_server_says(google, chat, waits, capsys):
    google.refuses(delay="37.2s")
    with pytest.raises(ModelRateLimitError):
        wait_for_quota(chat.model.invoke, "?")
    assert waits == [38, 38]  # three tries, two pauses
    assert "38 saniye" in capsys.readouterr().out


def test_full_quota_without_a_delay_waits_a_minute(google, chat, waits):
    google.refuses()

    def answer_later(seconds):
        waits.append(seconds)
        google.says("Merhaba")

    llm.sleep = answer_later
    assert wait_for_quota(chat.model.invoke, "?").text == "Merhaba"
    assert waits == [60]


@pytest.mark.parametrize(
    "answer",
    [
        {"quota": "GenerateRequestsPerDayPerProjectPerModel-FreeTier", "delay": "20s"},
        {"delay": "7200s"},
    ],
)
def test_daily_quota_is_not_waited_for(google, chat, waits, answer):
    google.refuses(**answer)
    with pytest.raises(ModelRateLimitError):
        wait_for_quota(chat.model.invoke, "?")
    assert waits == []


@pytest.mark.parametrize(
    ("answer", "quota"),
    [
        ({}, Quota(seconds=None, is_daily=False)),
        ({"delay": "37.2s"}, Quota(seconds=38, is_daily=False)),
        ({"delay": "7200s"}, Quota(seconds=7200, is_daily=True)),
        (
            {"quota": "GenerateRequestsPerDayPerProjectPerModel-FreeTier", "delay": "33249s"},
            Quota(seconds=33249, is_daily=True),
        ),
    ],
)
def test_the_error_says_which_quota_is_used_up(google, chat, answer, quota):
    google.refuses(**answer)
    with pytest.raises(ModelRateLimitError) as error:
        chat.model.invoke("?")
    assert read_quota(error.value) == quota


def test_web_request_does_not_wait_for_the_quota(google, chat, waits, fake_retriever):
    google.refuses(delay="37s")
    with pytest.raises(ModelRateLimitError):
        ask("Son gün?", fake_retriever, chat, lambda _: [])
    assert waits == [] and google.requests == 1


def test_other_errors_are_not_repeated(waits):
    def fail():
        raise ValueError("x")

    with pytest.raises(ValueError):
        wait_for_quota(fail)
    assert waits == []
