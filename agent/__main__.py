"""Work the queue, or one claim: uv run -m agent [CLM-1001]."""

import argparse
from typing import Any
from uuid import uuid4

from agent.api import Refused, call
from agent.main import run


def outcome(claim: dict[str, Any]) -> str:
    """Say in a few words where a claim ended up."""
    if claim["decision"] is None:
        return "no decision, back in the queue"
    if claim["decision"] != "approve":
        return claim["decision"]
    if claim["status"] == "awaiting_sign_off":
        payment = "waiting for sign-off"
    else:
        payment = "not paid" if claim["paid_amount"] is None else "paid"
    return f"approve, ${claim['payout']:,.2f}, {payment}"


def work(claim_id: str) -> None:
    """Run the agent on one claim and print the outcome."""
    print(f"{claim_id}: ", end="", flush=True)
    try:
        run(claim_id, f"{claim_id}-{uuid4().hex[:8]}")
        print(outcome(call("GET", f"/api/claims/{claim_id}")))
    except Refused as refusal:
        print(refusal)


def main(arguments: list[str] | None = None) -> None:
    """Work the claim named on the command line, or every waiting claim."""
    parser = argparse.ArgumentParser(
        prog="uv run -m agent", description="The UnderCover Agent."
    )
    parser.add_argument("claim_id", nargs="?", help="one claim, such as CLM-1001")
    claim_id = parser.parse_args(arguments).claim_id
    if claim_id:
        work(claim_id)
        return
    for claim in call("GET", "/api/claims"):
        if claim["status"] == "waiting":
            work(claim["claim_id"])


if __name__ == "__main__":
    main()
