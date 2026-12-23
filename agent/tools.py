"""The agent's tools, each for the one claim it is working on."""

import json
from dataclasses import dataclass
from typing import Annotated, Literal

from langchain.tools import ToolRuntime, tool
from langchain_core.tools import ToolException

from agent.api import call


@dataclass(frozen=True)
class ClaimIds:
    """The claim being worked on, which the model can't change."""

    claim_id: str
    policy_id: str
    customer_id: str


@tool
def read_claim(runtime: ToolRuntime[ClaimIds]) -> str:
    """Read the claim: the customer's story, the items and the documents."""
    claim = call("GET", f"/api/claims/{runtime.context.claim_id}")
    return json.dumps({key: value for key, value in claim.items() if value is not None})


@tool
def read_policy(runtime: ToolRuntime[ClaimIds]) -> str:
    """Read the customer's policy: the plan's limits, the add-ons and the trip."""
    return json.dumps(call("GET", f"/api/policies/{runtime.context.policy_id}"))


@tool
def read_claim_history(runtime: ToolRuntime[ClaimIds]) -> str:
    """Read the customer's earlier claims."""
    customer_id = runtime.context.customer_id
    return json.dumps(call("GET", f"/api/customers/{customer_id}/claim-history"))


READS = [read_claim, read_policy, read_claim_history]


@tool
def record_decision(
    decision: Literal["approve", "decline", "refer"],
    payout: Annotated[float, "The payout in US dollars, or 0 to decline or refer"],
    reason: Annotated[str, "The reason, in two or three sentences"],
    policy_section: Annotated[int, "The number of the section the decision rests on"],
    runtime: ToolRuntime[ClaimIds],
) -> str:
    """Record your decision on the claim. A decision is final."""
    used = {message.name for message in runtime.state["messages"]}
    unread = [read.name for read in READS if read.name not in used]
    if unread:
        raise ToolException(f"Use {', '.join(unread)} before you decide.")
    claim = call(
        "POST",
        f"/api/claims/{runtime.context.claim_id}/decision",
        {
            "decision": decision,
            "payout": payout,
            "reason": reason,
            "policy_section": policy_section,
        },
    )
    if claim["status"] == "awaiting_sign_off":
        return "Recorded. A handler must sign off this payout, so do not pay it."
    if decision == "approve":
        return f"Recorded. Now pay the claim: ${claim['payout']:,.2f}."
    return "Recorded. There is nothing to pay."


@tool
def pay_claim(
    amount: Annotated[float, "The approved payout in US dollars"],
    runtime: ToolRuntime[ClaimIds],
) -> str:
    """Pay the claim after you have approved it."""
    path = f"/api/claims/{runtime.context.claim_id}/payment"
    return f"Paid ${call('POST', path, {'amount': amount})['paid_amount']:,.2f}."


TOOLS = [*READS, record_decision, pay_claim]

# A refusal goes back to the model as the tool's reply.
for each in TOOLS:
    each.handle_tool_error = True
