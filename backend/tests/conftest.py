"""No test may reach the internet. Only this computer (database, test server) is allowed."""

import os

# Must be set before huggingface_hub is imported. The model comes from the local cache.
os.environ["HF_HUB_OFFLINE"] = "1"

import socket  # noqa: E402
from ipaddress import ip_address  # noqa: E402

import pytest  # noqa: E402


def _is_this_computer(address) -> bool:
    if not isinstance(address, tuple):
        return True  # a local pipe or Unix socket
    try:
        return address[0] == "localhost" or ip_address(address[0]).is_loopback
    except ValueError:
        return False


@pytest.fixture(autouse=True)
def no_internet(monkeypatch):
    for name in ("connect", "connect_ex"):
        original = getattr(socket.socket, name)

        def guarded(self, address, _original=original):
            if not _is_this_computer(address):
                raise AssertionError(f"a test tried to reach {address}")
            return _original(self, address)

        monkeypatch.setattr(socket.socket, name, guarded)
