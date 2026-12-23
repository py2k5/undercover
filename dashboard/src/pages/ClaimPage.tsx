import { Link, useParams } from "react-router";
import { type Claim, getClaim } from "../api";
import { ActivityPanel } from "../components/ActivityPanel";
import { CustomerPanel } from "../components/CustomerPanel";
import { DecisionPanel } from "../components/DecisionPanel";
import { PolicyPanel } from "../components/PolicyPanel";
import { StatusBadge } from "../components/StatusBadge";
import { SubmissionPanels } from "../components/SubmissionPanels";
import { formatDate, formatName } from "../format";
import { useApi } from "../useApi";

function ClaimDetails({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <>
      <header className="title">
        <h1>{claim.summary}</h1>
        <p>
          <StatusBadge status={claim.status} /> <code>{claim.claim_id}</code>{" "}
          {formatName(claim.claim_type)} in {claim.incident_location},{" "}
          {formatDate(claim.incident_date)}. Submitted{" "}
          {formatDate(claim.submitted_on)}.
        </p>
      </header>
      <div className="columns">
        <div>
          <DecisionPanel claim={claim} />
          <SubmissionPanels claim={claim} />
        </div>
        <div>
          <ActivityPanel claimId={claim.claim_id} />
          <PolicyPanel policyId={claim.policy_id} />
          <CustomerPanel customerId={claim.customer_id} />
        </div>
      </div>
    </>
  );
}

export function ClaimPage() {
  const { claimId = "" } = useParams();
  const { data: claim, error } = useApi(getClaim, claimId, 1000);
  return (
    <>
      <title>{`${claimId} | UnderCover`}</title>
      <Link to="/">Claims queue</Link>
      {error && <p role="alert">{error}</p>}
      {claim && <ClaimDetails key={claimId} claim={claim} />}
    </>
  );
}
