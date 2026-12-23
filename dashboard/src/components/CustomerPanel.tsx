import { getCustomer } from "../api";
import { formatDate, formatMoney, formatName } from "../format";
import { useApi } from "../useApi";
import { Facts } from "./Facts";
import { Panel } from "./Panel";

export function CustomerPanel({
  customerId,
}: Readonly<{ customerId: string }>) {
  const { data: customer } = useApi(getCustomer, customerId);
  if (!customer) return null;
  const { address } = customer;
  return (
    <Panel title="Customer">
      <Facts
        facts={[
          ["Name", customer.name],
          ["Email", customer.email],
          ["Phone", customer.phone],
          [
            "Address",
            `${address.street}, ${address.city}, ${address.state} ${address.zip}`,
          ],
          ["Customer since", formatDate(customer.customer_since)],
        ]}
      />
      <h3>Earlier claims</h3>
      {customer.previous_claims.length === 0 && <p>None</p>}
      <ul className="plain">
        {customer.previous_claims.map((claim) => (
          <li key={claim.claim_id} className="inset">
            <code>{claim.claim_id}</code> {claim.summary}
            <br />
            <span className="muted">
              Filed {formatDate(claim.filed_on)}. {formatName(claim.outcome)},{" "}
              {formatMoney(claim.amount_paid)} paid.
            </span>
          </li>
        ))}
      </ul>
    </Panel>
  );
}
