"""Reading UnderCover's records."""

import json
import sqlite3
from typing import Any, Literal

from fastapi import HTTPException

from backend.db import read_data
from backend.models import Claim, ClaimSummary, Policy

CLAIMS = """
    SELECT claims.*, customers.record ->> '$.name' AS customer_name,
           handlers.record ->> '$.name' AS handler_name
    FROM claims
    JOIN customers ON customers.customer_id = claims.record ->> '$.customer_id'
    LEFT JOIN handlers ON handlers.handler_id = claims.signed_off_by
"""


RECORDS = {
    "policy": "SELECT record FROM policies WHERE policy_id = ?",
    "customer": "SELECT record FROM customers WHERE customer_id = ?",
    "handler": "SELECT record FROM handlers WHERE handler_id = ?",
}


def claim_fields(row: sqlite3.Row) -> dict[str, Any]:
    """Join what the customer sent with where the claim stands."""
    return {
        **json.loads(row["record"]),
        **dict(row),
        "signed_off_by": row["handler_name"],
    }


def list_claims(connection: sqlite3.Connection) -> list[ClaimSummary]:
    """Return every claim in queue order."""
    rows = connection.execute(f"{CLAIMS} ORDER BY position")
    return [ClaimSummary.model_validate(claim_fields(row)) for row in rows]


def get_claim(connection: sqlite3.Connection, claim_id: str) -> Claim:
    """Return one claim in full."""
    row = connection.execute(f"{CLAIMS} WHERE claim_id = ?", [claim_id]).fetchone()
    if row is None:
        raise HTTPException(404, f"There is no claim {claim_id}.")
    return Claim.model_validate(claim_fields(row))


def get_record(
    connection: sqlite3.Connection,
    kind: Literal["policy", "customer", "handler"],
    record_id: str,
) -> dict[str, Any]:
    """Return a policy, a customer or a handler as it was loaded."""
    row = connection.execute(RECORDS[kind], [record_id]).fetchone()
    if row is None:
        raise HTTPException(404, f"There is no {kind} {record_id}.")
    return json.loads(row["record"])


def get_policy(connection: sqlite3.Connection, policy_id: str) -> Policy:
    """Return a policy with its plan's limits and its add-ons."""
    policy = get_record(connection, "policy", policy_id)
    reference = read_data("plans.json")
    plans = {plan["plan"]: plan for plan in reference["plans"]}
    add_ons = {add_on["add_on"]: add_on for add_on in reference["add_ons"]}
    return Policy.model_validate(
        {
            **policy,
            "plan": plans[policy["plan"]],
            "add_ons": [add_ons[name] for name in policy["add_ons"]],
        }
    )
