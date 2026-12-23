"""The agent's way to reach the backend."""

from typing import Any

import httpx
from langchain_core.tools import ToolException

BACKEND_URL = "http://127.0.0.1:8000"


class Refused(ToolException):
    """The backend refused a request, for the reason in the message."""


def client() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=10)


def call(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    """Call the backend and return its reply."""
    with client() as http:
        response = http.request(method, path, json=body)
    if response.is_client_error:
        raise Refused(str(response.json()["detail"]))
    response.raise_for_status()
    return response.json()
