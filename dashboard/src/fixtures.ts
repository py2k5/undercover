import { vi } from "vitest";
import type { Claim, Customer, Policy, PolicySection, Step } from "./api";

export const claim: Claim = {
  claim_id: "CLM-1003",
  policy_id: "POL-2003",
  customer_id: "CUS-3003",
  customer_name: "Aiko Tanaka",
  claim_type: "emergency_medical",
  submitted_on: "2026-07-06",
  incident_date: "2026-06-27",
  incident_location: "Lisbon, Portugal",
  summary: "Broken wrist in Lisbon",
  story: "I slipped on wet cobblestones.",
  items: [{ description: "Hospital visit", category: "medical", amount: 3800 }],
  amount_claimed: 3800,
  documents: [
    { name: "Hospital bill", type: "invoice", content: "Total: $3,800.00." },
  ],
  status: "waiting",
  decision: null,
  payout: null,
  reason: null,
  policy_section: null,
  decided_at: null,
  paid_amount: null,
  paid_at: null,
  signed_off_by: null,
  signed_off_at: null,
};

export const held: Claim = {
  ...claim,
  status: "awaiting_sign_off",
  decision: "approve",
  payout: 3750,
  reason: "The fracture is covered, less the $50.00 deductible.",
  policy_section: 7,
  decided_at: "2026-12-23T10:00:00+00:00",
};

export const signedOff: Claim = {
  ...held,
  status: "decided",
  paid_amount: 3750,
  paid_at: "2026-12-23T11:00:00+00:00",
  signed_off_by: "Dana Whitfield",
  signed_off_at: "2026-12-23T11:00:00+00:00",
};

const policy: Policy = {
  policy_id: "POL-2003",
  plan: {
    name: "UnderCover Premium",
    trip_cancellation_max: 5000,
    trip_delay_waiting_hours: 6,
    trip_delay_max: 800,
    baggage_delay_waiting_hours: 12,
    baggage_delay_max: 300,
    baggage_max: 1500,
    per_item_limit: 300,
    passport_max: 250,
    emergency_medical_max: 100000,
    deductible: 50,
  },
  add_ons: [
    { add_on: "adventure_sports", name: "Adventure Sports", effect: "" },
  ],
  purchased_on: "2026-05-04",
  sold_through: "Website",
  trip: {
    destination: "Lisbon, Portugal",
    departs_on: "2026-06-22",
    returns_on: "2026-07-01",
    trip_cost: 2900,
  },
  travelers: ["Aiko Tanaka"],
};

const customer: Customer = {
  name: "Aiko Tanaka",
  email: "aiko@example.com",
  phone: "+1 555 0100",
  customer_since: "2024-01-02",
  address: { street: "1 Main St", city: "Boise", state: "ID", zip: "83702" },
  previous_claims: [
    {
      claim_id: "CLM-0500",
      filed_on: "2025-02-03",
      summary: "Late bag in Oslo",
      outcome: "approved",
      amount_paid: 90,
    },
  ],
};

const sections: PolicySection[] = [
  {
    number: 7,
    title: "Emergency Medical",
    text: "We pay for necessary treatment.",
  },
];

const instructions = {
  text: "# The Agent\n\nDecide the claim.\n\n| Plan | Limit |\n|---|---|\n| First | $500 |",
};

const handlers = [
  { handler_id: "HND-01", name: "Dana Whitfield" },
  { handler_id: "HND-02", name: "Marcus Oyelaran" },
];

/** Makes the agent's steps from their kinds, names and contents. */
export const makeSteps = (
  ...steps: [kind: Step["kind"], name: string, content: string][]
): Step[] =>
  steps.map(([kind, name, content], index) => ({
    step_id: index + 1,
    thread_id: "thread-1",
    kind,
    name,
    content,
    created_at: "2026-12-23T10:00:00+00:00",
  }));

/** Answers the dashboard's requests, with any of the replies changed. */
export function stubBackend(changes: Record<string, unknown> = {}) {
  const replies: Record<string, unknown> = {
    "/api/claims": [claim],
    "/api/claims/CLM-1003": claim,
    "/api/claims/CLM-1003/steps": [],
    "/api/handlers": handlers,
    "/api/policies/POL-2003": policy,
    "/api/customers/CUS-3003": customer,
    "/api/policy-wording": sections,
    "/api/agent/instructions": instructions,
    ...changes,
  };
  const fetch = vi.fn((path: string) =>
    Promise.resolve(
      path in replies
        ? Response.json(replies[path])
        : Response.json(
            { detail: "There is no such record." },
            { status: 404 },
          ),
    ),
  );
  vi.stubGlobal("fetch", fetch);
  return { fetch, replies };
}
