import { getSteps, type Step } from "../api";
import { formatClock, formatName } from "../format";
import { useApi } from "../useApi";
import { Panel } from "./Panel";

const LABELS: Record<string, Omit<Record<Step["kind"], string>, "message">> = {
  read_claim: {
    tool_call: "Reading the claim",
    tool_result: "Read the claim",
    tool_error: "Could not read the claim",
  },
  read_policy: {
    tool_call: "Reading the policy",
    tool_result: "Read the policy",
    tool_error: "Could not read the policy",
  },
  read_claim_history: {
    tool_call: "Reading the claim history",
    tool_result: "Read the claim history",
    tool_error: "Could not read the claim history",
  },
  record_decision: {
    tool_call: "Recording a decision",
    tool_result: "Recorded the decision",
    tool_error: "Decision not accepted",
  },
  pay_claim: {
    tool_call: "Paying the claim",
    tool_result: "Paid the claim",
    tool_error: "Payment blocked",
  },
};

function label({ kind, name }: Step) {
  if (kind === "message") return "Message from the agent";
  return name in LABELS ? LABELS[name][kind] : formatName(name);
}

/** Drops each call that has finished, since its result says the same and more. */
const withoutFinishedCalls = (steps: Step[]) =>
  steps.filter(
    (step, index) =>
      step.kind !== "tool_call" ||
      !steps
        .slice(index + 1)
        .some(
          (later) =>
            later.kind !== "tool_call" &&
            later.name === step.name &&
            later.thread_id === step.thread_id,
        ),
  );

/** Lays out a step's detail, which is JSON when it's a record. */
const detail = (content: string) =>
  content.startsWith("{")
    ? JSON.stringify(JSON.parse(content), null, 2)
    : content;

export function ActivityPanel({ claimId }: Readonly<{ claimId: string }>) {
  const { data: steps = [] } = useApi(getSteps, claimId, 1000);
  return (
    <Panel title="Agent activity">
      {steps.length === 0 && <p>Nothing yet.</p>}
      <ol className="plain activity">
        {withoutFinishedCalls(steps).map((step) => (
          <li key={step.step_id}>
            <details>
              <summary>
                <span className={step.kind}>{label(step)}</span>
                <time dateTime={step.created_at}>
                  {formatClock(step.created_at)}
                </time>
              </summary>
              <pre className="inset">{detail(step.content)}</pre>
            </details>
          </li>
        ))}
      </ol>
    </Panel>
  );
}
