"""Downloads single pages politely: robots.txt first, pauses between all requests."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urljoin, urlsplit

import httpx
from protego import Protego

USER_AGENT = "uniweg/0.1 (private, non-commercial; reads admission pages)"
ROBOT_NAME = "uniweg"
MIN_DELAY_SECONDS = 5
MAX_REDIRECTS = 5
MAX_BYTES = 30 * 1024 * 1024
REFUSED = {401, 403, 429, 451}


class Blocked(Exception):
    """The site does not want automatic access. The page has to be saved by hand."""


class Failed(Exception):
    """Something is broken. Trying again later may help."""


@dataclass(frozen=True)
class Page:
    content: bytes
    media_type: Literal["html", "pdf"]


def open_client() -> httpx.Client:
    # Servers often close idle connections after five seconds, which is exactly how
    # long we pause. So no connection is kept for the next request.
    return httpx.Client(timeout=30, limits=httpx.Limits(max_keepalive_connections=0))


def media_type_of(content: bytes, content_type: str = "text/html") -> Literal["html", "pdf"]:
    if content.startswith(b"%PDF-"):
        return "pdf"
    if content.strip() and content_type.split(";")[0].strip().lower() in (
        "text/html",
        "application/xhtml+xml",
    ):
        return "html"
    raise Failed(f"Ne HTML ne PDF (sunucu: {content_type or 'tür yok'}, {len(content)} bayt)")


def _site(url: str) -> str:
    """uni.de for www.uni.de. Enough for German universities, which use .de and .eu."""
    return ".".join((urlsplit(url).hostname or "").split(".")[-2:])


def _redirect_target(url: str, response: httpx.Response) -> str:
    try:
        target = urljoin(url, response.headers["location"])
        urlsplit(target).port  # noqa: B018  reading it raises if the port is impossible
    except (KeyError, ValueError) as error:
        raise Failed("Sunucu geçersiz bir adrese yönlendirdi") from error
    return target


class Downloader:
    def __init__(
        self,
        client: httpx.Client,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ):
        self._client = client
        self._sleep = sleep
        self._clock = clock
        self._last_request: float | None = None
        self._robots: dict[str, Protego] = {}

    def get(self, url: str) -> Page:
        start = url
        for _ in range(MAX_REDIRECTS + 1):
            # Every hop is checked, because a redirect can lead to a closed area.
            delay = self._check_robots(url)
            response = self._request(url, delay)
            if response.is_redirect:
                url = _redirect_target(url, response)
                if urlsplit(url).scheme != "https" or _site(url) != _site(start):
                    raise Failed(f"Üniversite sitesinin dışına yönlendirdi: {url}")
                continue
            if response.status_code in REFUSED:
                raise Blocked(f"Site otomatik erişimi reddetti (HTTP {response.status_code})")
            if response.status_code != 200:
                raise Failed(f"HTTP {response.status_code}")
            kind = media_type_of(response.content, response.headers.get("content-type", ""))
            return Page(response.content, kind)
        raise Failed("Çok fazla yönlendirme")

    def _check_robots(self, url: str) -> float:
        """Raises Blocked if the page is closed to robots. Returns the pause to keep."""
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._robots:
            self._robots[origin] = self._read_robots(origin)
        robots = self._robots[origin]
        if not robots.can_fetch(url, ROBOT_NAME):
            raise Blocked("robots.txt bu sayfayı otomatik okumaya kapatıyor")
        return max(MIN_DELAY_SECONDS, robots.crawl_delay(ROBOT_NAME) or 0)

    def _read_robots(self, origin: str) -> Protego:
        url = f"{origin}/robots.txt"
        for _ in range(MAX_REDIRECTS + 1):
            response = self._request(url, MIN_DELAY_SECONDS)
            if not response.is_redirect:
                break
            url = _redirect_target(url, response)
            if _site(url) != _site(origin):
                raise Failed("robots.txt başka bir siteye yönlendiriyor")
        status = response.status_code
        if status == 200:
            return Protego.parse(response.text)
        # The standard would allow the page here. A site that hides even its rules
        # probably does not want robots, so we stay out.
        if status in REFUSED:
            raise Blocked(f"robots.txt okunamıyor (HTTP {status})")
        if 400 <= status < 500:
            return Protego.parse("")  # no rules
        raise Failed(f"robots.txt okunamadı (HTTP {status})")

    def _request(self, url: str, delay: float) -> httpx.Response:
        if self._last_request is not None:
            wait = self._last_request + delay - self._clock()
            if wait > 0:
                self._sleep(wait)
        try:
            request = self._client.build_request("GET", url, headers={"User-Agent": USER_AGENT})
            response = self._client.send(request, stream=True, follow_redirects=False)
            try:
                chunks, size = [], 0
                for chunk in response.iter_bytes():
                    size += len(chunk)
                    if size > MAX_BYTES:
                        raise Failed("Dosya çok büyük")
                    chunks.append(chunk)
            finally:
                response.close()
        except httpx.HTTPError as error:
            raise Failed(f"Bağlantı hatası: {type(error).__name__}") from error
        finally:
            self._last_request = self._clock()
        # iter_bytes() has already unpacked gzip, so the encoding header must go.
        # Raw bytes, because some servers send letters such as "Ä" in a header.
        headers = [(k, v) for k, v in response.headers.raw if k.lower() != b"content-encoding"]
        return httpx.Response(response.status_code, headers=headers, content=b"".join(chunks))
