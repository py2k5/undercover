import { getPolicy, type Policy } from "../api";
import { formatDate, formatMoney } from "../format";
import { useApi } from "../useApi";
import { type Fact, Facts } from "./Facts";
import { Panel } from "./Panel";

const limits = ({ plan }: Policy): Fact[] => [
  ["Cancellation and interruption", formatMoney(plan.trip_cancellation_max)],
  ["Trip delay", formatMoney(plan.trip_delay_max)],
  [
    "Trip delay waiting period",
    `${String(plan.trip_delay_waiting_hours)} hours`,
  ],
  ["Baggage delay", formatMoney(plan.baggage_delay_max)],
  [
    "Baggage delay waiting period",
    `${String(plan.baggage_delay_waiting_hours)} hours`,
  ],
  ["Baggage", formatMoney(plan.baggage_max)],
  ["Per item", formatMoney(plan.per_item_limit)],
  ["Passport", formatMoney(plan.passport_max)],
  ["Emergency medical", formatMoney(plan.emergency_medical_max)],
  ["Deductible", formatMoney(plan.deductible)],
];

export function PolicyPanel({ policyId }: Readonly<{ policyId: string }>) {
  const { data: policy } = useApi(getPolicy, policyId);
  if (!policy) return null;
  const { trip } = policy;
  return (
    <Panel title="Policy">
      <Facts
        facts={[
          ["Policy", <code>{policy.policy_id}</code>],
          ["Plan", policy.plan.name],
          [
            "Add-ons",
            policy.add_ons.map(({ name }) => name).join(", ") || "None",
          ],
          [
            "Bought",
            `${formatDate(policy.purchased_on)}, ${policy.sold_through}`,
          ],
          ["Trip", trip.destination],
          [
            "Dates",
            `${formatDate(trip.departs_on)} to ${formatDate(trip.returns_on)}`,
          ],
          ["Trip cost", <code>{formatMoney(trip.trip_cost)}</code>],
          ["Travelers", policy.travelers.join(", ")],
        ]}
      />
      <h3>Limits</h3>
      <div className="limits">
        <Facts facts={limits(policy)} />
      </div>
    </Panel>
  );
}
