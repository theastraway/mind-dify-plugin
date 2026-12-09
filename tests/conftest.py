"""Mocked-HTTP fixtures: every request goes to an httpx.MockTransport, never the network."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import httpx
import pytest

import utils.mind_client as mind_client

FAKE_KEY = "mind_test_0000000000000000"


class Recorder:
    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.routes: dict[tuple[str, str], Callable[[httpx.Request], httpx.Response]] = {}

    def on(self, method: str, path: str, status: int = 200, body: Any = None) -> None:
        def handler(_req: httpx.Request) -> httpx.Response:
            if isinstance(body, str):
                return httpx.Response(status, text=body)
            return httpx.Response(status, json=body if body is not None else {})

        self.routes[(method, path)] = handler

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        handler = self.routes.get((request.method, request.url.path))
        if handler is None:
            return httpx.Response(404, json={"detail": f"unmocked {request.method} {request.url.path}"})
        return handler(request)

    @property
    def last(self) -> httpx.Request:
        return self.requests[-1]

    def last_json(self) -> Any:
        return json.loads(self.last.content)


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> Recorder:
    rec = Recorder()
    transport = httpx.MockTransport(rec.handle)
    real_client = httpx.Client

    def client_factory(*args: Any, **kwargs: Any) -> httpx.Client:
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(mind_client.httpx, "Client", client_factory)
    return rec


@pytest.fixture
def creds() -> dict[str, str]:
    return {"api_key": FAKE_KEY}
