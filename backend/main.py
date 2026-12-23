"""The UnderCover backend."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend import records
from backend.db import Connection, database_path
from backend.models import (
    Claim,
    ClaimHistory,
    ClaimSummary,
    Customer,
    Handler,
    Policy,
    PolicySection,
)
from backend.seed import seed
from backend.wording import policy_sections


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
