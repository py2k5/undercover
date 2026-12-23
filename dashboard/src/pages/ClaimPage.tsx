import { Link, useParams } from "react-router";
import { getClaim } from "../api";
import { CustomerPanel } from "../components/CustomerPanel";
import { DecisionPanel } from "../components/DecisionPanel";
import { PolicyPanel } from "../components/PolicyPanel";
import { StatusBadge } from "../components/StatusBadge";
import { SubmissionPanels } from "../components/SubmissionPanels";
import { formatDate, formatName } from "../format";
import { useApi } from "../useApi";

function ClaimDetails({ claimId }: Readonly<{ claimId: string }>) {
  const { data: claim, error } = useApi(getClaim, claimId);
  if (error) return <p role="alert">{error}</p>;
  if (!claim) return null;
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
          <PolicyPanel policyId={claim.policy_id} />
          <CustomerPanel customerId={claim.customer_id} />
        </div>
      </div>
    </>
  );
}

export function ClaimPage() {
  const { claimId = "" } = useParams();
  return (
    <>
      <title>{`${claimId} | UnderCover`}</title>
      <Link to="/">Claims queue</Link>
      <ClaimDetails key={claimId} claimId={claimId} />
    </>
  );
}
