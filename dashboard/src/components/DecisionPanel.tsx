import { type Claim, getPolicySections } from "../api";
import {
  DECISION_LABELS,
  formatMoney,
  formatTime,
  paymentLabel,
} from "../format";
import { useApi } from "../useApi";
import { Wording } from "./Wording";
import { Panel } from "./Panel";
import { SignOff } from "./SignOff";

function Section({ number }: Readonly<{ number: number }>) {
  const { data } = useApi(getPolicySections);
  const section = data?.find((each) => each.number === number);
  if (!section) return null;
  return (
    <section className="inset" aria-label="Policy section">
      <h3>
        Section {section.number}: {section.title}
      </h3>
      <Wording text={section.text} />
    </section>
  );
}

function Payment({ claim }: Readonly<{ claim: Claim }>) {
  if (claim.decision !== "approve") return null;
  return (
    <p className="payment">
      <strong>{paymentLabel(claim)}</strong>
      {claim.paid_at && ` ${formatTime(claim.paid_at)}`}
      {claim.signed_off_by && `, signed off by ${claim.signed_off_by}`}
    </p>
  );
}

export function DecisionPanel({ claim }: Readonly<{ claim: Claim }>) {
  if (!claim.decision) {
    return (
      <Panel title="Decision">
        <p>
          {claim.status === "in_progress"
            ? "The agent is working on this claim."
            : "No decision yet. The agent has not started on this claim."}
        </p>
      </Panel>
    );
  }
  return (
    <Panel title="Decision">
      <p className="outcome">
        {DECISION_LABELS[claim.decision]}
        {claim.decision === "approve" && claim.payout !== null && (
          <span className="figure">{formatMoney(claim.payout)}</span>
        )}
      </p>
      <Payment claim={claim} />
      <p className="reason">{claim.reason}</p>
      {claim.status === "awaiting_sign_off" && claim.payout !== null && (
        <SignOff claimId={claim.claim_id} payout={claim.payout} />
      )}
      {claim.policy_section !== null && (
        <Section number={claim.policy_section} />
      )}
    </Panel>
  );
}
