"""Deployment files: the API is reachable only through the HTTPS proxy, and only the proxy's X-Forwarded-For
header is believed, so the website chatbot's limits and the admin login lockout see each visitor's real address."""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

BACKEND = Path(__file__).resolve().parents[1]
DOCKERFILE = (BACKEND / "Dockerfile").read_text(encoding="utf-8")


def _trusted_proxies() -> str:
    m = re.search(r"^ENV FORWARDED_ALLOW_IPS=(\S+)$", DOCKERFILE, re.MULTILINE)
    assert m, "the image must set FORWARDED_ALLOW_IPS (uvicorn reads it)"
    return m.group(1)


async def _client_seen(peer: str, forwarded_for: str | None = None) -> str:
    """The client address the app gets for a request from `peer`, as uvicorn's --proxy-headers resolves it."""
    seen: dict[str, str] = {}

    async def app(scope, receive, send):  # noqa: ANN001, ANN202
        seen["client"] = scope["client"][0]

    headers = [(b"x-forwarded-for", forwarded_for.encode())] if forwarded_for else []
    scope = {"type": "http", "scheme": "http", "client": (peer, 51000), "headers": headers}
    await ProxyHeadersMiddleware(app, trusted_hosts=_trusted_proxies())(scope, None, None)
    return seen["client"]


def test_server_does_not_trust_every_forwarded_header():
    assert "--forwarded-allow-ips" not in DOCKERFILE  # the trusted list comes from FORWARDED_ALLOW_IPS
    assert "*" not in _trusted_proxies()


def test_only_the_api_is_published_and_only_on_localhost():
    compose = yaml.safe_load((BACKEND / "docker-compose.yml").read_text(encoding="utf-8"))
    services = compose["services"]
    ports = services["api"]["ports"]
    assert ports and all(str(p).startswith("127.0.0.1:") for p in ports)
    assert [name for name, svc in services.items() if "ports" in svc] == ["api"]  # db and redis stay internal


async def test_visitor_address_comes_from_the_proxy_only():
    # Through the proxy (a proxy container, or one on the host via the Docker gateway): the visitor's address.
    assert await _client_seen("172.18.0.1", "203.0.113.7") == "203.0.113.7"
    assert await _client_seen("192.168.32.5", "203.0.113.7") == "203.0.113.7"
    # A visitor who writes their own header still gets their real address, which the proxy appends last.
    assert await _client_seen("172.18.0.1", "198.51.100.9, 203.0.113.7") == "203.0.113.7"
    # Straight to the API from elsewhere: the header is ignored.
    assert await _client_seen("203.0.113.7", "198.51.100.9") == "203.0.113.7"
    assert await _client_seen("10.0.0.8", "198.51.100.9") == "10.0.0.8"
