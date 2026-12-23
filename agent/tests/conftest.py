from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from agent import api, main
from backend.main import app


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def stub():
    """Return a function that makes a stub model from its replies."""
    return lambda replies: StubModel(messages=iter(replies))


@pytest.fixture
def backend(tmp_path, monkeypatch) -> Iterator[TestClient]:
    """Give the agent a backend with a freshly loaded database."""
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(api, "client", lambda: TestClient(app))
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def use_stub(backend, stub, monkeypatch):
    """Return a function that gives every run of the agent the same replies."""
    return lambda replies: monkeypatch.setattr(main, "model", lambda: stub(replies))
