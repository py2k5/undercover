from concurrent.futures import ThreadPoolExecutor

import pytest

from backend.db import connect
from backend.seed import seed


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_seed_resets_the_queue_while_the_backend_runs(client):
    connection = connect()
    with connection:
        connection.execute("UPDATE claims SET status = 'decided'")
    connection.close()
    assert client.get("/api/claims").json()[0]["status"] == "decided"
    assert seed() == {"claims": 25, "policies": 50, "customers": 49, "handlers": 3}
    assert client.get("/api/claims").json()[0]["status"] == "waiting"


def test_list_claims(client):
    claims = client.get("/api/claims").json()
    assert [claim["claim_id"] for claim in claims] == [
        f"CLM-{number}" for number in range(1001, 1026)
    ]
    assert {claim["status"] for claim in claims} == {"waiting"}
    assert claims[0]["customer_name"] == "Maya Patel"
    assert all(claim["customer_name"] for claim in claims)


def test_get_claim(client):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["story"].startswith("My flight home from Rome")
    assert [item["amount"] for item in claim["items"]] == [245, 95, 80]
    assert claim["amount_claimed"] == 420
    assert len(claim["documents"]) == 4
    assert claim["decision"] is None
    assert claim["paid_amount"] is None


def test_get_policy(client):
    policy = client.get("/api/policies/POL-2001").json()
    assert policy["plan"]["name"] == "UnderCover Premium"
    assert policy["plan"]["trip_delay_waiting_hours"] == 6
    assert policy["add_ons"] == []
    assert policy["trip"]["returns_on"] == "2026-06-18"


def test_get_policy_with_an_add_on(client):
    policy = client.get("/api/policies/POL-2009").json()
    assert policy["add_ons"][0]["name"] == "Electronics Plus"
    assert policy["add_ons"][0]["electronics_per_item_limit"] == 1200


def test_claim_history_leaves_out_contact_details(client):
    history = client.get("/api/customers/CUS-3001/claim-history").json()
    assert set(history) == {
        "customer_id",
        "name",
        "customer_since",
        "previous_claims",
    }
    assert history["previous_claims"][0]["claim_id"] == "CLM-0412"


def test_get_customer(client):
    customer = client.get("/api/customers/CUS-3001").json()
    assert customer["email"] == "maya.patel@example.com"
    assert customer["address"]["city"] == "Jersey City"


def test_list_handlers(client):
    handlers = client.get("/api/handlers").json()
    assert [handler["name"] for handler in handlers] == [
        "Dana Whitfield",
        "Marcus Oyelaran",
        "Priya Raman",
    ]


def test_list_policy_sections(client):
    sections = client.get("/api/policy-wording").json()
    assert [section["number"] for section in sections] == list(range(1, 13))
    assert sections[2]["title"] == "Trip Delay"
    assert sections[2]["text"].startswith("We pay when your carrier delays you")


def test_instructions_include_the_policy_wording(client):
    text = client.get("/api/agent/instructions").json()["text"]
    assert text.startswith("# The UnderCover Agent")
    assert "## 10. How we work out your payment" in text


@pytest.mark.parametrize(
    ("path", "detail"),
    [
        ("/api/claims/CLM-9999", "There is no claim CLM-9999."),
        ("/api/policies/POL-9999", "There is no policy POL-9999."),
        ("/api/customers/CUS-9999", "There is no customer CUS-9999."),
        ("/api/customers/CUS-9999/claim-history", "There is no customer CUS-9999."),
    ],
)
def test_unknown_id(client, path, detail):
    response = client.get(path)
    assert response.status_code == 404
    assert response.json() == {"detail": detail}


def test_many_requests_at_once(client):
    with ThreadPoolExecutor(20) as pool:
        codes = pool.map(
            lambda _: client.get("/api/claims/CLM-1001").status_code, range(200)
        )
    assert set(codes) == {200}


def test_every_operation_is_described_and_has_no_optional_inputs(client):
    spec = client.get("/openapi.json").json()
    for path in spec["paths"].values():
        for operation in path.values():
            assert "_api_" not in operation["operationId"]
            assert operation["description"].endswith(".")
            assert "\n" not in operation["description"]
            assert all(item["required"] for item in operation.get("parameters", []))
            if "requestBody" in operation:
                body = operation["requestBody"]
                assert body["required"]
                name = body["content"]["application/json"]["schema"]["$ref"]
                schema = spec["components"]["schemas"][name.rsplit("/", 1)[-1]]
                assert set(schema["required"]) == set(schema["properties"])
