"""The policy wording."""

import re

from backend.db import DATA
from backend.models import PolicySection


def policy_wording() -> str:
    """Return the policy wording in full."""
    return (DATA / "policy_wording.md").read_text(encoding="utf-8")


def policy_sections() -> list[PolicySection]:
    """Split the policy wording at its numbered headings."""
    parts = re.split(r"^## (\d+)\. (.+)$", policy_wording(), flags=re.MULTILINE)
    return [
        PolicySection(number=int(number), title=title, text=text.strip())
        for number, title, text in zip(
            parts[1::3], parts[2::3], parts[3::3], strict=True
        )
    ]
