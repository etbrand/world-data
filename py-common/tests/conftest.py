import json
from typing import Callable

import httpx
import pytest

from worlddata_core import http
from worlddata_core.cache import api_cache, wb_cache


@pytest.fixture(autouse=True)
def empty_caches(tmp_path, monkeypatch):
    """Every test starts with empty caches and its own disk cache folder."""
    monkeypatch.setenv("WORLDDATA_CACHE_DIR", str(tmp_path / "cache"))
    api_cache.clear()
    wb_cache.clear()
    yield
    api_cache.clear()
    wb_cache.clear()


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """No real requests: a test that doesn't mock responses fails loudly."""

    def refuse(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"Unexpected request: {request.method} {request.url}")

    monkeypatch.setattr(http, "TRANSPORT", httpx.MockTransport(refuse))


@pytest.fixture
def respond(monkeypatch) -> Callable:
    """respond(handler): requests go to `handler(request)`, which returns an
    httpx.Response, or a JSON-able value for a 200 JSON response. Returns the
    list of requests made."""

    def install(handler: Callable) -> list[httpx.Request]:
        requests: list[httpx.Request] = []

        def transport(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            out = handler(request)
            return out if isinstance(out, httpx.Response) else httpx.Response(200, json=out)

        monkeypatch.setattr(http, "TRANSPORT", httpx.MockTransport(transport))
        return requests

    return install


def json_response(body, status: int = 200) -> httpx.Response:
    return httpx.Response(status, content=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
