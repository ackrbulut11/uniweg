"""The language of the texts the backend writes: Turkish, German or English.

The code contains the Turkish text, and config/translations/ has the other two for it.
Quotes from official pages are never translated.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from functools import cache
from typing import Literal, get_args

import yaml
from starlette.datastructures import Headers

from app.catalog import CONFIG_DIR

Language = Literal["de", "en", "tr"]
LANGUAGES: tuple[Language, ...] = get_args(Language)

# Commands and tests do not choose a language and get the texts as they are in the code.
_current: ContextVar[Language] = ContextVar("language", default="tr")


def language() -> Language:
    return _current.get()


@contextmanager
def use_language(chosen: Language) -> Iterator[None]:
    token = _current.set(chosen)
    try:
        yield
    finally:
        _current.reset(token)


@cache
def translations(chosen: Language) -> dict[str, str]:
    if chosen == "tr":
        return {}
    path = CONFIG_DIR / "translations" / f"{chosen}.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def t(text: str, **values) -> str:
    """The text in the language of the request. A text without translation stays Turkish."""
    translated = translations(language()).get(text, text)
    return translated.format(**values) if values else translated


def choose(header: str) -> Language:
    """Accept-Language -> one of our languages. Somebody who reads none of them gets German."""
    wanted = [part.split(";")[0].strip()[:2].lower() for part in header.split(",")]
    if not any(wanted):
        return "tr"
    return next((code for code in wanted if code in LANGUAGES), "de")


class LanguageMiddleware:
    """Plain ASGI: a value set here also reaches the threads that run the endpoints."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        with use_language(choose(Headers(scope=scope).get("accept-language", ""))):
            await self.app(scope, receive, send)
