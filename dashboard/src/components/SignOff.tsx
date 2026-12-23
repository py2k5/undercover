import { type SyntheticEvent, useState } from "react";
import { getHandlers, signOff } from "../api";
import { formatMoney } from "../format";
import { useApi } from "../useApi";

/** Lets a handler sign off a payout over the limit, which pays it. */
export function SignOff({
  claimId,
  payout,
}: Readonly<{ claimId: string; payout: number }>) {
  const { data: handlers = [] } = useApi(getHandlers);
  const [handlerId, setHandlerId] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function submit() {
    setSaving(true);
    setError("");
    // The claim page refreshes and drops this form once the claim is paid.
    await signOff(claimId, handlerId).catch((reason: unknown) => {
      setError((reason as Error).message);
      setSaving(false);
    });
  }

  function onSubmit(event: SyntheticEvent) {
    event.preventDefault();
    void submit();
  }

  return (
    <form className="inset sign-off" aria-label="Sign-off" onSubmit={onSubmit}>
      <p>
        This payout is over the limit, so it is not paid until a handler signs
        it off.
      </p>
      <label>
        Handler
        <select
          value={handlerId}
          onChange={(event) => {
            setHandlerId(event.target.value);
          }}
        >
          <option value="">Choose your name</option>
          {handlers.map((handler) => (
            <option key={handler.handler_id} value={handler.handler_id}>
              {handler.name}
            </option>
          ))}
        </select>
      </label>
      <button type="submit" disabled={!handlerId || saving}>
        Sign off and pay {formatMoney(payout)}
      </button>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}
