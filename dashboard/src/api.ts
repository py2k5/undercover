export type Status =
  "waiting" | "in_progress" | "awaiting_sign_off" | "decided";
export type Decision = "approve" | "decline" | "refer";

export interface ClaimSummary {
  claim_id: string;
  customer_name: string;
  claim_type: string;
  summary: string;
  submitted_on: string;
  amount_claimed: number;
  status: Status;
  decision: Decision | null;
  payout: number | null;
  paid_amount: number | null;
}

export interface Claim extends ClaimSummary {
  policy_id: string;
  customer_id: string;
  incident_date: string;
  incident_location: string;
  story: string;
  items: { description: string; category: string; amount: number }[];
  documents: { name: string; type: string; content: string }[];
  reason: string | null;
  policy_section: number | null;
  decided_at: string | null;
  paid_at: string | null;
  signed_off_by: string | null;
  signed_off_at: string | null;
}

export interface Policy {
  policy_id: string;
  plan: {
    name: string;
    trip_cancellation_max: number;
    trip_delay_waiting_hours: number;
    trip_delay_max: number;
    baggage_delay_waiting_hours: number;
    baggage_delay_max: number;
    baggage_max: number;
    per_item_limit: number;
    passport_max: number;
    emergency_medical_max: number;
    deductible: number;
  };
  add_ons: { add_on: string; name: string; effect: string }[];
  purchased_on: string;
  sold_through: string;
  trip: {
    destination: string;
    departs_on: string;
    returns_on: string;
    trip_cost: number;
  };
  travelers: string[];
}

export interface Customer {
  name: string;
  email: string;
  phone: string;
  customer_since: string;
  address: { street: string; city: string; state: string; zip: string };
  previous_claims: {
    claim_id: string;
    filed_on: string;
    summary: string;
    outcome: string;
    amount_paid: number;
  }[];
}

export interface PolicySection {
  number: number;
  title: string;
  text: string;
}

export interface Handler {
  handler_id: string;
  name: string;
}

export interface Step {
  step_id: number;
  thread_id: string;
  kind: "tool_call" | "tool_result" | "tool_error" | "message";
  name: string;
  content: string;
  created_at: string;
}

async function request(path: string, options?: RequestInit): Promise<unknown> {
  const response = await fetch(`/api${path}`, options).catch(() => undefined);
  if (!response || response.status >= 500) {
    throw new Error(
      "Can't reach the claims system. Check that the backend is running.",
    );
  }
  const body: unknown = await response.json();
  if (!response.ok) throw new Error((body as { detail: string }).detail);
  return body;
}

export const getClaims = () => request("/claims") as Promise<ClaimSummary[]>;

export const getClaim = (id: string) =>
  request(`/claims/${id}`) as Promise<Claim>;

export const getPolicy = (id: string) =>
  request(`/policies/${id}`) as Promise<Policy>;

export const getCustomer = (id: string) =>
  request(`/customers/${id}`) as Promise<Customer>;

export const getPolicySections = () =>
  request("/policy-wording") as Promise<PolicySection[]>;

export const getInstructions = () =>
  request("/agent/instructions") as Promise<{ text: string }>;

export const getHandlers = () => request("/handlers") as Promise<Handler[]>;

export const getSteps = (id: string) =>
  request(`/claims/${id}/steps`) as Promise<Step[]>;

export const signOff = (claimId: string, handlerId: string) =>
  request(`/claims/${claimId}/sign-off`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ handler_id: handlerId }),
  });
