"""The rules for working a claim: start, decide, pay, sign off and release."""

import sqlite3
from datetime import UTC, datetime
from typing import NoReturn

from fastapi import HTTPException

from backend.db import read_data
from backend.models import Claim, NewDecision, NewStep, Step
from backend.records import get_claim, get_record
from backend.wording import policy_sections

STANDING = {
    "waiting": "waiting in the queue",
    "in_progress": "already in progress",
    "awaiting_sign_off": "already decided and waiting for sign-off",
    "decided": "already decided",
}


def now() -> str:
    """Return the time now, in UTC."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def approval_limit() -> float:
    """Return the payout above which a handler must sign off."""
    return read_data("company.json")["payout_approval_limit"]


def refuse_as_it_stands(connection: sqlite3.Connection, claim_id: str) -> NoReturn:
    """Refuse a change that doesn't fit where the claim stands."""
    status = get_claim(connection, claim_id).status
    raise HTTPException(409, f"{claim_id} is {STANDING[status]}.")


def start(connection: sqlite3.Connection, claim_id: str) -> Claim:
    """Take a waiting claim to work on."""
    with connection:
        started = connection.execute(
            "UPDATE claims SET status = 'in_progress' "
            "WHERE claim_id = ? AND status = 'waiting'",
            [claim_id],
        )
    if started.rowcount == 0:
        refuse_as_it_stands(connection, claim_id)
    return get_claim(connection, claim_id)


def release(connection: sqlite3.Connection, claim_id: str) -> Claim:
    """Put a claim back in the queue if it's still undecided."""
    with connection:
        connection.execute(
            "UPDATE claims SET status = 'waiting' "
            "WHERE claim_id = ? AND status = 'in_progress'",
            [claim_id],
        )
    return get_claim(connection, claim_id)


def decide(connection: sqlite3.Connection, claim_id: str, new: NewDecision) -> Claim:
    """Record the decision on a claim in progress."""
    payout = round(new.payout, 2)
    if (new.decision == "approve") != (payout > 0):
        raise HTTPException(
            422,
            "An approval needs a payout above zero. "
            "A decline or a referral needs a payout of zero.",
        )
    if new.policy_section not in {section.number for section in policy_sections()}:
        raise HTTPException(
            422, f"The policy wording has no section {new.policy_section}."
        )
    status = "awaiting_sign_off" if payout > approval_limit() else "decided"
    with connection:
        decided = connection.execute(
            "UPDATE claims SET status = ?, decision = ?, payout = ?, reason = ?, "
            "policy_section = ?, decided_at = ? "
            "WHERE claim_id = ? AND status = 'in_progress'",
            [
                status,
                new.decision,
                payout,
                new.reason,
                new.policy_section,
                now(),
                claim_id,
            ],
        )
    if decided.rowcount == 0:
        refuse_as_it_stands(connection, claim_id)
    return get_claim(connection, claim_id)


def pay(connection: sqlite3.Connection, claim_id: str, amount: float) -> Claim:
    """Pay an approved claim, unless it still needs a handler's sign-off."""
    claim = get_claim(connection, claim_id)
    if claim.decision != "approve" or claim.payout is None:
        raise HTTPException(409, f"{claim_id} is not approved, so it can't be paid.")
    limit = approval_limit()
    if claim.payout > limit and claim.signed_off_at is None:
        raise HTTPException(
            403, f"A payout over ${limit:,.2f} is paid when a handler signs it off."
        )
    if round(amount, 2) != claim.payout:
        raise HTTPException(
            409,
            f"The approved payout is ${claim.payout:,.2f}, "
            "so that is the amount to pay.",
        )
    with connection:
        paid = connection.execute(
            "UPDATE claims SET paid_amount = payout, paid_at = ? "
            "WHERE claim_id = ? AND paid_amount IS NULL",
            [now(), claim_id],
        )
    if paid.rowcount == 0:
        raise HTTPException(409, f"{claim_id} has already been paid.")
    return get_claim(connection, claim_id)


def sign_off(connection: sqlite3.Connection, claim_id: str, handler_id: str) -> Claim:
    """Record a handler's sign-off and pay the claim, together."""
    handler = get_record(connection, "handler", handler_id)
    if not handler["can_approve_over_limit"]:
        raise HTTPException(403, f"{handler['name']} can't sign off this payout.")
    time = now()
    with connection:
        signed = connection.execute(
            "UPDATE claims SET status = 'decided', signed_off_by = ?, "
            "signed_off_at = ?, paid_amount = payout, paid_at = ? "
            "WHERE claim_id = ? AND status = 'awaiting_sign_off'",
            [handler_id, time, time, claim_id],
        )
    if signed.rowcount == 0:
        refuse_as_it_stands(connection, claim_id)
    return get_claim(connection, claim_id)


def add_step(connection: sqlite3.Connection, claim_id: str, new: NewStep) -> Step:
    """Record one thing the agent did on a claim."""
    get_claim(connection, claim_id)
    with connection:
        row = connection.execute(
            "INSERT INTO steps "
            "(claim_id, thread_id, kind, name, content, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?) RETURNING *",
            [claim_id, new.thread_id, new.kind, new.name, new.content, now()],
        ).fetchone()
    return Step.model_validate(dict(row))


def list_steps(connection: sqlite3.Connection, claim_id: str) -> list[Step]:
    """Return what the agent did on a claim, in order."""
    get_claim(connection, claim_id)
    rows = connection.execute(
        "SELECT * FROM steps WHERE claim_id = ? ORDER BY step_id", [claim_id]
    )
    return [Step.model_validate(dict(row)) for row in rows]
