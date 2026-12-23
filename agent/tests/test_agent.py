from itertools import count

import pytest
from langchain_core.messages import AIMessage

from agent import __main__ as command
from agent import main
from agent.api import Refused
from agent.tools import TOOLS

CLAIM = "/api/claims/CLM-1003"
READS = ("read_claim", "read_policy", "read_claim_history")
numbers = count()


def use(*names, **arguments):
    """Return a reply that calls each named tool with the same arguments."""
    return AIMessage(
        content="",
        tool_calls=[
            {"name": name, "args": arguments, "id": str(next(numbers))}
            for name in names
        ],
    )


def decision(kind, payout):
    """Return a reply that records a decision."""
    return use(
        "record_decision",
        decision=kind,
        payout=payout,
        reason="A broken wrist on the trip is covered.",
        policy_section=7,
    )


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"


def test_the_model_never_chooses_an_id():
    for tool in TOOLS:
        assert not [name for name in tool.args if name.endswith("_id")]
        assert "runtime" not in tool.args


def test_approve_and_pay(backend, stub):
    replies = [
        use("read_claim"),
        use("read_policy", "read_claim_history"),
        decision("approve", 420),
        use("pay_claim", amount=420),
        AIMessage(content="Approved and paid."),
    ]
    assert main.run("CLM-1003", "thread-1", stub(replies)) == "Approved and paid."
    claim = backend.get(CLAIM).json()
    assert claim["status"] == "decided"
    assert claim["paid_amount"] == 420
    steps = backend.get(f"{CLAIM}/steps").json()
    assert {step["thread_id"] for step in steps} == {"thread-1"}
    taken = [(step["kind"], step["name"]) for step in steps]
    assert taken[:4] == [
        ("tool_call", "read_claim"),
        ("tool_result", "read_claim"),
        ("tool_call", "read_policy"),
        ("tool_call", "read_claim_history"),
    ]
    # Tools called together can finish in any order.
    assert set(taken[4:6]) == {
        ("tool_result", "read_policy"),
        ("tool_result", "read_claim_history"),
    }
    assert taken[6:] == [
        ("tool_call", "record_decision"),
        ("tool_result", "record_decision"),
        ("tool_call", "pay_claim"),
        ("tool_result", "pay_claim"),
        ("message", "agent"),
    ]
    assert "POL-2003" in steps[1]["content"]
    assert steps[7]["content"] == "Recorded. Now pay the claim: $420.00."


def test_the_agent_must_read_everything_before_it_decides(backend, stub):
    replies = [
        use("read_claim", "read_policy"),
        decision("decline", 0),
        AIMessage(content="Declined."),
    ]
    main.run("CLM-1003", "thread-1", stub(replies))
    assert backend.get(CLAIM).json()["decision"] is None
    refused = backend.get(f"{CLAIM}/steps").json()[-2]
    assert refused["kind"] == "tool_error"
    assert refused["content"] == "Use read_claim_history before you decide."


def test_the_agent_cannot_pay_over_the_limit(backend, stub):
    replies = [
        use(*READS),
        decision("approve", 3750),
        use("pay_claim", amount=3750),
        AIMessage(content="A handler must sign this off."),
    ]
    main.run("CLM-1003", "thread-1", stub(replies))
    claim = backend.get(CLAIM).json()
    assert claim["status"] == "awaiting_sign_off"
    assert claim["paid_amount"] is None
    blocked = backend.get(f"{CLAIM}/steps").json()[-2]
    assert blocked["kind"] == "tool_error"
    assert "when a handler signs it off" in blocked["content"]


def test_the_agent_can_correct_itself(backend, stub):
    replies = [
        use(*READS),
        decision("maybe", 0),
        decision("decline", 500),
        decision("decline", 0),
        AIMessage(content="Declined."),
    ]
    main.run("CLM-1003", "thread-1", stub(replies))
    assert backend.get(CLAIM).json()["decision"] == "decline"


def test_no_decision_puts_the_claim_back(backend, stub):
    main.run("CLM-1003", "thread-1", stub([AIMessage(content="I am not sure.")]))
    assert backend.get(CLAIM).json()["status"] == "waiting"


def test_a_loop_stops_and_puts_the_claim_back(backend, stub):
    forever = (use("read_claim") for _ in count())
    assert main.run("CLM-1003", "thread-1", stub(forever)) == "Stopped after 25 turns."
    assert backend.get(CLAIM).json()["status"] == "waiting"


@pytest.mark.parametrize("error", [ValueError, KeyboardInterrupt])
def test_a_failure_puts_the_claim_back(backend, stub, error):
    def fail():
        yield use("read_claim")
        raise error

    with pytest.raises(error):
        main.run("CLM-1003", "thread-1", stub(fail()))
    assert backend.get(CLAIM).json()["status"] == "waiting"


def test_a_decided_claim_is_refused(backend, stub):
    replies = [use(*READS), decision("decline", 0), AIMessage("Done")]
    main.run("CLM-1003", "thread-1", stub(replies))
    with pytest.raises(Refused, match="CLM-1003 is already decided"):
        main.run("CLM-1003", "thread-2", stub([]))


@pytest.mark.parametrize(
    ("replies", "outcome"),
    [
        ([decision("refer", 0)], "refer"),
        (
            [decision("approve", 420), use("pay_claim", amount=420)],
            "approve, $420.00, paid",
        ),
        ([decision("approve", 420)], "approve, $420.00, not paid"),
        ([decision("approve", 3750)], "approve, $3,750.00, waiting for sign-off"),
        ([], "no decision, back in the queue"),
    ],
)
def test_command_for_one_claim(use_stub, capsys, replies, outcome):
    use_stub([use(*READS), *replies, AIMessage("Done")])
    command.main(["CLM-1003"])
    assert capsys.readouterr().out == f"CLM-1003: {outcome}\n"


def test_command_for_an_unknown_claim(use_stub, capsys):
    use_stub([])
    command.main(["CLM-9999"])
    assert capsys.readouterr().out == "CLM-9999: There is no claim CLM-9999.\n"


def test_command_for_the_queue(backend, use_stub, capsys):
    use_stub([use(*READS), decision("decline", 0), AIMessage("Done")])
    command.main(["CLM-1002"])
    capsys.readouterr()
    command.main([])
    lines = capsys.readouterr().out.splitlines()
    assert lines[:2] == ["CLM-1001: decline", "CLM-1003: decline"]
    assert len(lines) == 24
    assert {claim["status"] for claim in backend.get("/api/claims").json()} == {
        "decided"
    }
