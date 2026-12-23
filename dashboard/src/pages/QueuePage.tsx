import { Link } from "react-router";
import { type ClaimSummary, getClaims, type Status } from "../api";
import { StatusBadge } from "../components/StatusBadge";
import {
  DECISION_LABELS,
  formatDate,
  formatMoney,
  formatName,
  paymentLabel,
  STATUS_LABELS,
} from "../format";
import { useApi } from "../useApi";

const STATUSES = Object.keys(STATUS_LABELS) as Status[];

function Outcome({ claim }: Readonly<{ claim: ClaimSummary }>) {
  if (!claim.decision) return null;
  return (
    <>
      {DECISION_LABELS[claim.decision]}
      {claim.decision === "approve" && claim.payout !== null && (
        <>
          {" "}
          <span className="number">{formatMoney(claim.payout)}</span>
          {claim.status === "decided" && (
            <span className="muted note">{paymentLabel(claim)}</span>
          )}
        </>
      )}
    </>
  );
}

function Row({ claim }: Readonly<{ claim: ClaimSummary }>) {
  return (
    <tr>
      <td>
        <Link to={`/claims/${claim.claim_id}`}>{claim.claim_id}</Link>
      </td>
      <td>
        {claim.customer_name}
        <span className="muted note">{formatDate(claim.submitted_on)}</span>
      </td>
      <td>
        {claim.summary}
        <span className="muted note">{formatName(claim.claim_type)}</span>
      </td>
      <td className="amount">{formatMoney(claim.amount_claimed)}</td>
      <td>
        <StatusBadge status={claim.status} />
      </td>
      <td>
        <Outcome claim={claim} />
      </td>
    </tr>
  );
}

export function QueuePage() {
  const { data: claims, error } = useApi(getClaims, "", 2000);
  return (
    <>
      <title>Claims queue | UnderCover</title>
      <h1>Claims queue</h1>
      {error && <p role="alert">{error}</p>}
      {claims && (
        <>
          <ul className="counts" aria-label="Claims by status">
            {STATUSES.map((status) => (
              <li key={status} className={status}>
                <span className="figure">
                  {claims.filter((claim) => claim.status === status).length}
                </span>
                {STATUS_LABELS[status]}
              </li>
            ))}
          </ul>
          <div className="panel">
            <table className="queue">
              <thead>
                <tr>
                  <th>Claim</th>
                  <th>Customer</th>
                  <th>What happened</th>
                  <th className="amount">Claimed</th>
                  <th>Status</th>
                  <th>Decision</th>
                </tr>
              </thead>
              <tbody>
                {claims.map((claim) => (
                  <Row key={claim.claim_id} claim={claim} />
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
