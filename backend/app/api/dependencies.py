from collections.abc import Iterator
from datetime import date, datetime
from ipaddress import ip_address
from typing import Annotated
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException, Request
from psycopg import Connection

from app.language import t


def get_connection(request: Request) -> Iterator[Connection]:
    with request.app.state.pool.connection() as conn:
        yield conn


def get_today() -> date:
    """Deadlines are German dates."""
    return datetime.now(ZoneInfo("Europe/Berlin")).date()


Db = Annotated[Connection, Depends(get_connection)]
Today = Annotated[date, Depends(get_today)]


def _is_loopback_ip(text: str) -> bool:
    try:
        return ip_address(text.strip()).is_loopback
    except ValueError:
        return False


def _is_local_host(url: str) -> bool:
    try:
        host = urlsplit(url).hostname
    except ValueError:
        return False
    return host is not None and (host == "localhost" or _is_loopback_ip(host))


def require_local(request: Request) -> None:
    """Review pages work only in a browser on this computer.

    The Vite proxy connects from loopback for everyone, so the forwarded address is
    checked too. Host and Origin stop other websites from reaching the API through
    the user's own browser.
    """
    forwarded = request.headers.get("x-forwarded-for")
    addresses = [request.client.host if request.client else ""]
    addresses += forwarded.split(",") if forwarded else []
    origin = request.headers.get("origin")
    allowed = (
        all(map(_is_loopback_ip, addresses))
        and _is_local_host("//" + request.headers.get("host", ""))
        and (origin is None or _is_local_host(origin))
    )
    if not allowed:
        raise HTTPException(403, t("Onay ekranı yalnızca bu bilgisayarda açılır."))
