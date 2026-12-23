from concurrent.futures import ThreadPoolExecutor

import pytest

APPROVAL = {
    "decision": "approve",
    "payout": 420,
    "reason": "The delay was over the waiting period.",
    "policy_section": 3,
}
OVER_LIMIT = APPROVAL | {"payout": 3750, "policy_section": 7}
DECLINE = APPROVAL | {"decision": "decline", "payout": 0}
REFER = APPROVAL | {"decision": "refer", "payout": 0}


@pytest.fixture
def post(client):
    """Return a function that calls an operation on CLM-1001."""

    def call(operation, body=None):
        return client.post(f"/api/claims/CLM-1001/{operation}", json=body)

    return call


@pytest.fixture
def decided(post):
    """Return a function that starts CLM-1001 and decides it."""

    def decide(decision):
        post("start")
        return post("decision", decision)

    return decide


@pytest.fixture
def get(client):
    """Return a function that reads CLM-1001."""
    return lambda: client.get("/api/claims/CLM-1001").json()


def test_start(post, get):
    assert post("start").json()["status"] == "in_progress"
    assert get()["status"] == "in_progress"


def test_start_twice(post):
    post("start")
    response = post("start")
    assert response.status_code == 409
    assert response.json() == {"detail": "CLM-1001 is already in progress."}


def test_release_returns_a_claim_to_the_queue(post, get):
    post("start")
    assert post("release").json()["status"] == "waiting"
    assert get()["status"] == "waiting"


@pytest.mark.parametrize("decision", [APPROVAL, OVER_LIMIT, DECLINE, REFER])
def test_release_leaves_a_decision_alone(post, decided, decision):
    before = decided(decision).json()
    assert post("release").json() == before


def test_approve_and_pay(post, get, decided):
    claim = decided(APPROVAL).json()
    assert claim["status"] == "decided"
    assert claim["payout"] == 420
    assert claim["reason"] == APPROVAL["reason"]
    assert claim["policy_section"] == 3
    assert claim["decided_at"]
    assert claim["paid_amount"] is None
    assert post("payment", {"amount": 420}).status_code == 200
    assert get()["paid_amount"] == 420
    assert get()["paid_at"]


@pytest.mark.parametrize("decision", [DECLINE, REFER])
def test_nothing_to_pay(post, get, decided, decision):
    assert decided(decision).json()["status"] == "decided"
    response = post("payment", {"amount": 420})
    assert response.status_code == 409
    assert response.json()["detail"] == "CLM-1001 is not approved, so it can't be paid."
    assert get()["paid_amount"] is None


def test_payment_before_a_decision(post):
    post("start")
    assert post("payment", {"amount": 420}).status_code == 409


def test_payment_over_the_limit_is_blocked(post, get, decided):
    assert decided(OVER_LIMIT).json()["status"] == "awaiting_sign_off"
    response = post("payment", {"amount": 3750})
    assert response.status_code == 403
    assert response.json()["detail"] == (
        "A payout over $1,000.00 is paid when a handler signs it off."
    )
    assert post("payment", {"amount": 1000}).status_code == 403
    assert get()["paid_amount"] is None
    assert get()["status"] == "awaiting_sign_off"


def test_sign_off_pays(post, get, decided):
    decided(OVER_LIMIT)
    assert post("sign-off", {"handler_id": "HND-01"}).status_code == 200
    claim = get()
    assert claim["status"] == "decided"
    assert claim["paid_amount"] == 3750
    assert claim["paid_at"]
    assert claim["signed_off_by"] == "Dana Whitfield"
    assert claim["signed_off_at"]


def test_payment_after_sign_off(post, decided):
    decided(OVER_LIMIT)
    post("sign-off", {"handler_id": "HND-01"})
    response = post("payment", {"amount": 3750})
    assert response.status_code == 409
    assert response.json()["detail"] == "CLM-1001 has already been paid."


@pytest.mark.parametrize(
    ("payout", "status", "code"),
    [(1000, "decided", 200), (1000.01, "awaiting_sign_off", 403)],
)
def test_the_limit_itself(post, decided, payout, status, code):
    claim = decided(APPROVAL | {"payout": payout}).json()
    assert claim["status"] == status
    assert post("payment", {"amount": payout}).status_code == code


def test_second_payment(post, get, decided):
    decided(APPROVAL)
    post("payment", {"amount": 420})
    assert post("payment", {"amount": 420}).status_code == 409
    assert get()["paid_amount"] == 420


@pytest.mark.parametrize("operation", ["start", "payment"])
def test_only_one_of_many_at_once_succeeds(post, decided, operation):
    if operation == "payment":
        decided(APPROVAL)
    with ThreadPoolExecutor(10) as pool:
        codes = pool.map(
            lambda _: post(operation, {"amount": 420}).status_code, range(10)
        )
    assert sorted(codes) == [200] + [409] * 9


def test_payment_of_another_amount(post, get, decided):
    decided(APPROVAL)
    response = post("payment", {"amount": 500})
    assert response.status_code == 409
    assert response.json()["detail"] == (
        "The approved payout is $420.00, so that is the amount to pay."
    )
    assert get()["paid_amount"] is None


def test_decision_on_a_claim_not_started(post):
    response = post("decision", APPROVAL)
    assert response.status_code == 409
    assert response.json() == {"detail": "CLM-1001 is waiting in the queue."}


@pytest.mark.parametrize("first", [APPROVAL, OVER_LIMIT, DECLINE, REFER])
def test_second_decision(post, get, decided, first):
    decided(first)
    assert post("decision", DECLINE).status_code == 409
    assert get()["decision"] == first["decision"]
    assert post("start").status_code == 409


@pytest.mark.parametrize(
    "change",
    [
        {"payout": 0},
        {"payout": -5},
        {"payout": 0.001},
        {"decision": "decline"},
        {"decision": "refer"},
        {"decision": "maybe"},
        {"policy_section": 13},
        {"reason": ""},
    ],
)
def test_decision_that_makes_no_sense(post, get, decided, change):
    assert decided(APPROVAL | change).status_code == 422
    assert get()["status"] == "in_progress"


@pytest.mark.parametrize("first", [None, APPROVAL, DECLINE])
def test_sign_off_when_none_is_needed(post, get, decided, first):
    if first:
        decided(first)
    assert post("sign-off", {"handler_id": "HND-01"}).status_code == 409
    assert get()["signed_off_by"] is None
    assert get()["paid_amount"] is None


def test_sign_off_by_an_unknown_handler(post, get, decided):
    decided(OVER_LIMIT)
    response = post("sign-off", {"handler_id": "HND-99"})
    assert response.status_code == 404
    assert response.json() == {"detail": "There is no handler HND-99."}
    assert get()["paid_amount"] is None


def test_steps_keep_their_order(post, client):
    names = ["read_claim", "read_policy", "read_claim", "record_decision"]
    for name in names:
        step = {"thread_id": "t1", "kind": "tool_call", "name": name, "content": "{}"}
        assert post("steps", step).status_code == 200
    steps = client.get("/api/claims/CLM-1001/steps").json()
    assert [step["name"] for step in steps] == names
    assert steps[0]["thread_id"] == "t1"
    assert steps[0]["created_at"]
    assert client.get("/api/claims/CLM-1002/steps").json() == []


@pytest.mark.parametrize(
    ("operation", "body"),
    [
        ("start", None),
        ("release", None),
        ("decision", APPROVAL),
        ("payment", {"amount": 420}),
        ("sign-off", {"handler_id": "HND-01"}),
        (
            "steps",
            {"thread_id": "t", "kind": "message", "name": "agent", "content": ""},
        ),
    ],
)
def test_unknown_claim(client, operation, body):
    response = client.post(f"/api/claims/CLM-9999/{operation}", json=body)
    assert response.status_code == 404
