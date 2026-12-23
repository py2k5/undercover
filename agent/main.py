"""The UnderCover Agent."""

import json
import os
from collections.abc import Iterator

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.errors import GraphRecursionError
from pydantic import SecretStr

from agent.api import call
from agent.tools import TOOLS, ClaimIds

load_dotenv(override=True)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
MAX_TURNS = 25


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def steps(message: AnyMessage) -> Iterator[dict[str, str]]:
    """Describe a message from the agent as steps for the dashboard."""
    if isinstance(message, ToolMessage):
        kind = "tool_error" if message.status == "error" else "tool_result"
        yield {"kind": kind, "name": message.name or "", "content": message.text}
    if isinstance(message, AIMessage):
        if message.text:
            yield {"kind": "message", "name": "agent", "content": message.text}
        for tool_call in message.tool_calls:
            yield {
                "kind": "tool_call",
                "name": tool_call["name"],
                "content": json.dumps(tool_call["args"]),
            }


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one claim and return its final reply."""

    def record(step: dict[str, str]) -> None:
        call("POST", f"{claim_path}/steps", {"thread_id": thread_id, **step})

    claim_path = f"/api/claims/{claim_id}"
    agent = create_agent(
        llm or model(),
        tools=TOOLS,
        system_prompt=call("GET", "/api/agent/instructions")["text"],
        context_schema=ClaimIds,
    )
    claim = call("POST", f"{claim_path}/start")
    reply = ""
    try:
        for update in agent.stream(
            {"messages": [{"role": "user", "content": f"Work claim {claim_id}."}]},
            config={
                "configurable": {"thread_id": thread_id},
                "recursion_limit": MAX_TURNS,
            },
            context=ClaimIds(claim_id, claim["policy_id"], claim["customer_id"]),
            stream_mode="updates",
        ):
            for node in update.values():
                for message in node["messages"]:
                    reply = message.text
                    for step in steps(message):
                        record(step)
    except GraphRecursionError:
        reply = f"Stopped after {MAX_TURNS} turns."
        record({"kind": "message", "name": "agent", "content": reply})
    finally:
        call("POST", f"{claim_path}/release")
    return reply
