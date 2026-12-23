"""Load UnderCover's records into the database: uv run -m backend.seed."""

import json

from backend.db import connect, read_data

TABLES = {
    "claims": """
        claim_id TEXT PRIMARY KEY,
        position INTEGER NOT NULL,
        record TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'waiting',
        decision TEXT,
        payout REAL,
        reason TEXT,
        policy_section INTEGER,
        decided_at TEXT,
        paid_amount REAL,
        paid_at TEXT,
        signed_off_by TEXT,
        signed_off_at TEXT
    """,
    "policies": "policy_id TEXT PRIMARY KEY, record TEXT NOT NULL",
    "customers": "customer_id TEXT PRIMARY KEY, record TEXT NOT NULL",
    "handlers": "handler_id TEXT PRIMARY KEY, record TEXT NOT NULL",
    "steps": """
        step_id INTEGER PRIMARY KEY,
        claim_id TEXT NOT NULL,
        thread_id TEXT NOT NULL,
        kind TEXT NOT NULL,
        name TEXT NOT NULL,
        content TEXT NOT NULL,
        created_at TEXT NOT NULL
    """,
}


def seed() -> dict[str, int]:
    """Reset the database to the records in data/ and count what was loaded."""
    claims = read_data("claims.json")
    policies = read_data("policies.json")
    customers = read_data("customers.json")
    handlers = read_data("handlers.json")
    connection = connect()
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        for table, columns in TABLES.items():
            connection.execute(f"DROP TABLE IF EXISTS {table}")
            connection.execute(f"CREATE TABLE {table} ({columns})")
        connection.executemany(
            "INSERT INTO claims (claim_id, position, record) VALUES (?, ?, ?)",
            [
                (claim["claim_id"], position, json.dumps(claim))
                for position, claim in enumerate(claims)
            ],
        )
        connection.executemany(
            "INSERT INTO policies VALUES (?, ?)",
            [(policy["policy_id"], json.dumps(policy)) for policy in policies],
        )
        connection.executemany(
            "INSERT INTO customers VALUES (?, ?)",
            [(customer["customer_id"], json.dumps(customer)) for customer in customers],
        )
        connection.executemany(
            "INSERT INTO handlers VALUES (?, ?)",
            [(handler["handler_id"], json.dumps(handler)) for handler in handlers],
        )
    connection.close()
    return {
        "claims": len(claims),
        "policies": len(policies),
        "customers": len(customers),
        "handlers": len(handlers),
    }


if __name__ == "__main__":
    loaded = ", ".join(f"{count} {table}" for table, count in seed().items())
    print(f"Loaded {loaded}")
