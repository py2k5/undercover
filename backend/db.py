"""The UnderCover database, and the files it starts from."""

import json
import os
import sqlite3
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"


def read_data(name: str) -> Any:
    """Read one of the JSON files in data/."""
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def database_path() -> Path:
    """Return the database file, which UNDERCOVER_DB can change."""
    return Path(os.getenv("UNDERCOVER_DB") or ROOT / "undercover.db")


def connect() -> sqlite3.Connection:
    """Open the database."""
    # FastAPI can open a connection in one worker thread and use it in another.
    connection = sqlite3.connect(database_path(), check_same_thread=False)
    connection.row_factory = sqlite3.Row
    return connection


def get_connection() -> Iterator[sqlite3.Connection]:
    """Give one request its own connection."""
    connection = connect()
    yield connection
    connection.close()


Connection = Annotated[sqlite3.Connection, Depends(get_connection)]
