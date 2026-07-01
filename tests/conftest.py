"""Shared test fakes.

These let the whole agent pipeline run in CI with no ANTHROPIC_API_KEY and no live
server: the Anthropic client is scripted, and HTTP calls are served by the FastAPI app
in-process via httpx's ASGI transport.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from fastapi.testclient import TestClient

from services.mock_apis import app


# --- Fake Anthropic content blocks / responses ------------------------------------

@dataclass
class TextBlock:
    text: str
    type: str = "text"


@dataclass
class ToolUseBlock:
    name: str
    input: dict
    id: str = "toolu_test"
    type: str = "tool_use"


@dataclass
class FakeResponse:
    content: list[Any]
    stop_reason: str


@dataclass
class FakeParse:
    parsed_output: Any


class FakeMessages:
    def __init__(self, parse_output, create_script):
        self._parse_output = parse_output
        self._create_script = list(create_script)

    def parse(self, **_kwargs):
        return FakeParse(parsed_output=self._parse_output)

    def create(self, **_kwargs):
        if not self._create_script:
            return FakeResponse(content=[TextBlock("done")], stop_reason="end_turn")
        return self._create_script.pop(0)


@dataclass
class FakeAnthropic:
    parse_output: Any = None
    create_script: list = field(default_factory=list)

    def __post_init__(self):
        self.messages = FakeMessages(self.parse_output, self.create_script)


@pytest.fixture
def asgi_http_client():
    """A sync client that serves requests from the mock FastAPI app in-process.

    FastAPI's TestClient is an httpx.Client whose transport always routes to the app
    regardless of host, so absolute URLs like http://localhost:8000/eligibility work
    without a live server.
    """
    client = TestClient(app)
    yield client
    client.close()
