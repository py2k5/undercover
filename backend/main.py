"""The UnderCover backend."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend import claims, records
from backend.db import Connection, database_path
from backend.models import (
    Claim,
    ClaimHistory,
    ClaimSummary,
    Customer,
    Handler,
    Instructions,
    NewDecision,
    NewPayment,
    NewSignOff,
    NewStep,
    Policy,
    PolicySection,
    Step,
)
from backend.seed import seed
from backend.wording import agent_instructions, policy_sections


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Load the records the first time the backend starts."""
    if not database_path().exists():
        seed()
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims(connection: Connection) -> list[ClaimSummary]:
    """List every claim in queue order."""
    return records.list_claims(connection)


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str, connection: Connection) -> Claim:
    """Get a claim in full, with its decision and payment."""
    return records.get_claim(connection, claim_id)


@app.get(
    "/api/policies/{policy_id}",
    operation_id="get_policy",
    response_model_exclude_none=True,
)
def get_policy(policy_id: str, connection: Connection) -> Policy:
    """Get a policy with its plan's limits and its add-ons."""
    return records.get_policy(connection, policy_id)


@app.get("/api/customers/{customer_id}", operation_id="get_customer")
def get_customer(customer_id: str, connection: Connection) -> Customer:
    """Get a customer with their contact details and earlier claims."""
    return Customer.model_validate(
        records.get_record(connection, "customer", customer_id)
    )


@app.get("/api/customers/{customer_id}/claim-history", operation_id="get_claim_history")
def get_claim_history(customer_id: str, connection: Connection) -> ClaimHistory:
    """Get a customer's earlier claims, without their contact details."""
    return ClaimHistory.model_validate(
        records.get_record(connection, "customer", customer_id)
    )


@app.get("/api/handlers", operation_id="list_handlers")
def list_handlers(connection: Connection) -> list[Handler]:
    """List the claims handlers."""
    rows = connection.execute("SELECT record FROM handlers ORDER BY handler_id")
    return [Handler.model_validate(json.loads(row["record"])) for row in rows]


@app.get("/api/policy-wording", operation_id="list_policy_sections")
def list_policy_sections() -> list[PolicySection]:
    """List the numbered sections of the policy wording."""
    return policy_sections()


@app.get("/api/agent/instructions", operation_id="get_instructions")
def get_instructions() -> Instructions:
    """Get the agent's instructions, with the policy wording it works from."""
    return Instructions(text=agent_instructions())


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str, connection: Connection) -> Claim:
    """Take a waiting claim to work on."""
    return claims.start(connection, claim_id)


@app.post("/api/claims/{claim_id}/release", operation_id="release_claim")
def release_claim(claim_id: str, connection: Connection) -> Claim:
    """Put a claim back in the queue if it is still undecided."""
    return claims.release(connection, claim_id)


@app.post("/api/claims/{claim_id}/steps", operation_id="add_step")
def add_step(claim_id: str, step: NewStep, connection: Connection) -> Step:
    """Record one thing the agent did on a claim."""
    return claims.add_step(connection, claim_id, step)


@app.get("/api/claims/{claim_id}/steps", operation_id="list_steps")
def list_steps(claim_id: str, connection: Connection) -> list[Step]:
    """List what the agent did on a claim, in order."""
    return claims.list_steps(connection, claim_id)


@app.post("/api/claims/{claim_id}/decision", operation_id="decide_claim")
def decide_claim(claim_id: str, decision: NewDecision, connection: Connection) -> Claim:
    """Record the decision on a claim in progress."""
    return claims.decide(connection, claim_id, decision)


@app.post("/api/claims/{claim_id}/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, payment: NewPayment, connection: Connection) -> Claim:
    """Pay an approved claim, unless it still needs a handler's sign-off."""
    return claims.pay(connection, claim_id, payment.amount)


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off_claim")
def sign_off_claim(
    claim_id: str, sign_off: NewSignOff, connection: Connection
) -> Claim:
    """Record a handler's sign-off and pay the claim."""
    return claims.sign_off(connection, claim_id, sign_off.handler_id)
