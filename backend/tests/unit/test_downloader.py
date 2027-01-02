"""The polite downloader, against a fake web server."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import httpx
import pytest

from app.sources.downloader import USER_AGENT, Blocked, Downloader, Failed, open_client

HTML = {"content-type": "text/html; charset=utf-8"}


class FakeWeb:
    """Answers from a dict of URL -> response, and records time without waiting."""

    def __init__(self, pages):
        self.pages = pages
        self.now = 0.0
        self.requests = []  # (time, url)

    def handle(self, request):
        self.requests.append((self.now, str(request.url)))
        assert request.headers["user-agent"] == USER_AGENT
        answer = self.pages.get(str(request.url), httpx.Response(404))
        if isinstance(answer, Exception):
            raise answer
        return answer

    def sleep(self, seconds):
        self.now += seconds

    def downloader(self):
        client = httpx.Client(transport=httpx.MockTransport(self.handle))
        return Downloader(client, sleep=self.sleep, clock=lambda: self.now)

    def get(self, url="https://www.uni.de/page"):
        return self.downloader().get(url)


def page(body=b"<html>ok</html>", **headers):
    return httpx.Response(200, content=body, headers=HTML | headers)


def robots(text, status=200):
    return httpx.Response(status, text=text)


def web(robots_text="", **pages):
    return FakeWeb(
        {"https://www.uni.de/robots.txt": robots(robots_text), "https://www.uni.de/page": page()}
        | {f"https://www.uni.de/{path}": answer for path, answer in pages.items()}
    )


def test_page_is_returned_byte_for_byte():
    body = "<html>\r\n größer </html>".encode("latin-1")
    fake = web(page=page(body))
    assert fake.get().content == body
    assert fake.get().media_type == "html"


def test_pdf_is_recognised_by_its_content():
    pdf = httpx.Response(
        200, content=b"%PDF-1.7 ...", headers={"content-type": "application/octet-stream"}
    )
    assert web(page=pdf).get().media_type == "pdf"


@pytest.mark.parametrize(
    "rules",
    [
        "User-agent: *\nDisallow: /page",
        "User-agent: *\nDisallow: /p*e$",  # wildcards are common and easy to miss
        "User-agent: uniweg\nDisallow: /\n\nUser-agent: *\nAllow: /",
    ],
)
def test_disallowed_page_is_never_requested(rules):
    fake = web(rules)
    with pytest.raises(Blocked):
        fake.get()
    assert [url for _, url in fake.requests] == ["https://www.uni.de/robots.txt"]


def test_rules_for_other_robots_do_not_apply():
    assert web("User-agent: GPTBot\nDisallow: /").get()


def test_missing_robots_file_means_allowed():
    fake = web()
    fake.pages["https://www.uni.de/robots.txt"] = robots("", status=404)
    assert fake.get()


@pytest.mark.parametrize("status", [401, 403])
def test_refused_robots_file_means_blocked(status):
    fake = web()
    fake.pages["https://www.uni.de/robots.txt"] = robots("", status=status)
    with pytest.raises(Blocked):
        fake.get()


@pytest.mark.parametrize("answer", [httpx.Response(503), httpx.ConnectError("down")])
def test_unreadable_robots_file_stops_the_download(answer):
    fake = web()
    fake.pages["https://www.uni.de/robots.txt"] = answer
    with pytest.raises(Failed):
        fake.get()
    assert len(fake.requests) == 1


def test_five_seconds_between_all_requests_and_robots_is_read_once():
    fake = web(a=page(), b=page())
    downloader = fake.downloader()
    downloader.get("https://www.uni.de/a")
    downloader.get("https://www.uni.de/b")
    assert [time for time, _ in fake.requests] == [0, 5, 10]


def test_longer_crawl_delay_is_respected():
    fake = web("User-agent: *\nCrawl-delay: 12")
    fake.get()
    assert [time for time, _ in fake.requests] == [0, 12]


@pytest.mark.parametrize("status", [401, 403, 429])
def test_refused_page_has_to_be_saved_by_hand(status):
    with pytest.raises(Blocked):
        web(page=httpx.Response(status)).get()


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(404),
        httpx.Response(500),
        httpx.ReadTimeout("slow"),
        httpx.Response(200, content=b"{}", headers={"content-type": "application/json"}),
        httpx.Response(200, content=b"<html>", headers={"content-type": "application/pdf"}),
        page(b""),
    ],
)
def test_broken_answers_are_failures(answer):
    with pytest.raises(Failed):
        web(page=answer).get()


def redirect(to):
    return httpx.Response(302, headers={"location": to})


def test_redirect_inside_the_university_is_followed():
    fake = web(page=redirect("https://info.uni.de/new"))
    fake.pages["https://info.uni.de/new"] = page(b"<html>new</html>")
    assert fake.get().content == b"<html>new</html>"
    assert "https://info.uni.de/robots.txt" in [url for _, url in fake.requests]


def test_redirect_to_a_disallowed_page_is_blocked():
    with pytest.raises(Blocked):
        web("User-agent: *\nDisallow: /secret", page=redirect("/secret")).get()


@pytest.mark.parametrize("to", ["https://portal.example/x", "https://notuni.de/x", "http://www.uni.de/x"])
def test_redirect_away_from_the_university_or_https_fails(to):
    fake = web(page=redirect(to))
    with pytest.raises(Failed):
        fake.get()
    assert len(fake.requests) == 2


BROKEN_REDIRECTS = [
    httpx.Response(302),
    httpx.Response(300, text="choices"),
    redirect("https://[www.uni.de/"),
    redirect("https://www.uni.de:99999999/"),
]


@pytest.mark.parametrize("answer", BROKEN_REDIRECTS)
def test_redirect_to_nowhere_is_a_failure(answer):
    with pytest.raises(Failed):
        web(page=answer).get()


@pytest.mark.parametrize("answer", BROKEN_REDIRECTS)
def test_robots_redirect_to_nowhere_is_a_failure(answer):
    fake = web()
    fake.pages["https://www.uni.de/robots.txt"] = answer
    with pytest.raises(Failed):
        fake.get()
    assert "https://www.uni.de/page" not in [url for _, url in fake.requests]


def test_endless_redirects_fail():
    with pytest.raises(Failed):
        web(page=redirect("/page")).get()


def test_oversized_answer_fails(monkeypatch):
    monkeypatch.setattr("app.sources.downloader.MAX_BYTES", 10)
    with pytest.raises(Failed):
        web(page=page(b"x" * 11)).get()


def test_each_request_opens_its_own_connection():
    # Servers close idle connections during the pause; reusing one then fails.
    connections = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"  # keeps connections open

        def do_GET(self):
            connections.append(self.client_address)
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Content-Length", "6")
            self.end_headers()
            self.wfile.write(b"<html>")

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with open_client() as client:
            Downloader(client, sleep=lambda _: None).get(f"http://127.0.0.1:{server.server_port}/a")
    finally:
        server.shutdown()
        server.server_close()
    assert len(connections) == 2  # robots.txt and the page
    assert len(set(connections)) == 2


def test_header_with_a_letter_outside_ascii_is_accepted():
    answer = httpx.Response(
        200,
        content=b"<html>ok</html>",
        headers=[
            (b"content-type", b"text/html"),
            (b"content-disposition", 'inline; filename="Ä.html"'.encode("latin-1")),
        ],
    )
    assert web(page=answer).get().content == b"<html>ok</html>"
