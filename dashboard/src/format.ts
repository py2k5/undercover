import type { ClaimSummary, Decision, Status } from "./api";

const dollars = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});
const day = new Intl.DateTimeFormat("en-US", {
  dateStyle: "medium",
  timeZone: "UTC",
});
const moment = new Intl.DateTimeFormat("en-US", {
  dateStyle: "medium",
  timeStyle: "short",
});

const clock = new Intl.DateTimeFormat("en-US", { timeStyle: "medium" });

export const STATUS_LABELS: Record<Status, string> = {
  waiting: "Waiting",
  in_progress: "In progress",
  awaiting_sign_off: "Waiting for sign-off",
  decided: "Decided",
};

export const DECISION_LABELS: Record<Decision, string> = {
  approve: "Approved",
  decline: "Declined",
  refer: "Referred",
};

export const formatMoney = (amount: number) => dollars.format(amount);

/** Formats a date with no time, such as 2026-06-18, as Jun 18, 2026. */
export const formatDate = (date: string) => day.format(new Date(date));

/** Formats a point in time in the reader's own time zone. */
export const formatTime = (time: string) => moment.format(new Date(time));

/** Formats the time of day, to the second. */
export const formatClock = (time: string) => clock.format(new Date(time));

/** Turns a name such as trip_delay into Trip delay. */
export function formatName(name: string) {
  const words = name.replaceAll("_", " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** Says where the payment on an approved claim stands. */
export function paymentLabel(claim: ClaimSummary) {
  if (claim.decision !== "approve") return "";
  if (claim.paid_amount !== null) return "Paid";
  return claim.status === "awaiting_sign_off"
    ? "Payment waits for sign-off"
    : "Not paid";
}
