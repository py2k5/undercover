"""The shapes of the backend's requests and responses."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field

Status = Literal["waiting", "in_progress", "awaiting_sign_off", "decided"]
Decision = Literal["approve", "decline", "refer"]
StepKind = Literal["tool_call", "tool_result", "tool_error", "message"]
Amount = Annotated[float, Field(ge=0, allow_inf_nan=False)]


class Item(BaseModel):
    """One thing a customer claims for."""

    description: str
    category: str
    amount: float


class Document(BaseModel):
    """A document sent with a claim, as text."""

    name: str
    type: str
    content: str


class ClaimSummary(BaseModel):
    """A claim as the queue shows it."""

    claim_id: str
    customer_name: str
    claim_type: str
    summary: str
    submitted_on: date
    amount_claimed: float
    status: Status
    decision: Decision | None
    payout: float | None
    paid_amount: float | None


class Claim(ClaimSummary):
    """A claim in full, with its decision and payment."""

    policy_id: str
    customer_id: str
    incident_date: date
    incident_location: str
    story: str
    items: list[Item]
    documents: list[Document]
    reason: str | None
    policy_section: int | None
    decided_at: str | None
    paid_at: str | None
    signed_off_by: str | None
    signed_off_at: str | None


class Plan(BaseModel):
    """A plan and its limits."""

    plan: str
    name: str
    trip_cancellation_max: float
    trip_delay_waiting_hours: int
    trip_delay_max: float
    baggage_delay_waiting_hours: int
    baggage_delay_max: float
    baggage_max: float
    per_item_limit: float
    passport_max: float
    emergency_medical_max: float
    deductible: float


class AddOn(BaseModel):
    """An add-on and what it does."""

    add_on: str
    name: str
    effect: str
    electronics_per_item_limit: float | None = None


class Trip(BaseModel):
    """The trip a policy covers."""

    destination: str
    departs_on: date
    returns_on: date
    trip_cost: float


class Policy(BaseModel):
    """A policy, with its plan's limits and its add-ons."""

    policy_id: str
    customer_id: str
    plan: Plan
    add_ons: list[AddOn]
    purchased_on: date
    sold_through: str
    trip: Trip
    travelers: list[str]
    status: str


class PreviousClaim(BaseModel):
    """An earlier claim by a customer."""

    claim_id: str
    filed_on: date
    incident_date: date
    claim_type: str
    summary: str
    outcome: str
    amount_paid: float


class ClaimHistory(BaseModel):
    """A customer's earlier claims, without their contact details."""

    customer_id: str
    name: str
    customer_since: date
    previous_claims: list[PreviousClaim]


class Address(BaseModel):
    """A customer's address."""

    street: str
    city: str
    state: str
    zip: str


class Customer(ClaimHistory):
    """A customer's full record."""

    email: str
    phone: str
    date_of_birth: date
    address: Address


class Handler(BaseModel):
    """A claims handler."""

    handler_id: str
    name: str
    role: str


class PolicySection(BaseModel):
    """A numbered section of the policy wording."""

    number: int
    title: str
    text: str


class NewDecision(BaseModel):
    """The agent's decision on a claim."""

    decision: Decision
    payout: Amount
    reason: Annotated[str, Field(min_length=1)]
    policy_section: int


class NewPayment(BaseModel):
    """A payment to make on a claim."""

    amount: Amount


class NewSignOff(BaseModel):
    """The handler who signs off a claim."""

    handler_id: str


class NewStep(BaseModel):
    """One thing the agent did on a claim."""

    thread_id: str
    kind: StepKind
    name: str
    content: str


class Step(NewStep):
    """A step, once it's recorded."""

    step_id: int
    created_at: str


class Instructions(BaseModel):
    """The agent's instructions, exactly as it receives them."""

    text: str
