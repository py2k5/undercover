import { cleanup, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { claim, held, signedOff, stubBackend } from "./fixtures";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function open(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

const panel = async (name: string) =>
  within(await screen.findByRole("region", { name }));

describe("the queue", () => {
  it("shows each claim and counts them by status", async () => {
    stubBackend({
      "/api/claims": [
        claim,
        { ...held, claim_id: "CLM-1004" },
        { ...signedOff, claim_id: "CLM-1005" },
        { ...held, claim_id: "CLM-1006", status: "decided", payout: 80 },
        { ...held, claim_id: "CLM-1007", status: "decided", decision: "refer" },
      ],
    });
    open("/");
    const link = await screen.findByRole("link", { name: "CLM-1003" });
    expect(link.getAttribute("href")).toBe("/claims/CLM-1003");
    const counts = screen.getByRole("list", { name: "Claims by status" });
    expect(
      within(counts)
        .getAllByRole("listitem")
        .map((item) => item.textContent),
    ).toEqual([
      "1Waiting",
      "0In progress",
      "1Waiting for sign-off",
      "3Decided",
    ]);
    const decisions = screen
      .getAllByRole("row")
      .slice(1)
      .map((row) => within(row).getAllByRole("cell").at(-1)?.textContent);
    expect(decisions).toEqual([
      "",
      "Approved $3,750.00",
      "Approved $3,750.00Paid",
      "Approved $80.00Not paid",
      "Referred",
    ]);
  });

  it("says when the backend can't be reached", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
    open("/");
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Can't reach the claims system");
  });
});

describe("a claim", () => {
  it("shows the claim in full before there is a decision", async () => {
    stubBackend();
    open("/claims/CLM-1003");
    expect(
      (await panel("Decision")).getByText(/No decision yet/),
    ).toBeDefined();
    expect((await panel("Story")).getByText(claim.story)).toBeDefined();
    expect(
      (await panel("Items claimed")).getAllByText("$3,800.00"),
    ).toHaveLength(2);
    expect(
      (await panel("Documents")).getByText("Total: $3,800.00."),
    ).toBeDefined();
    const policy = await panel("Policy");
    expect(policy.getByText("UnderCover Premium")).toBeDefined();
    expect(policy.getByText("Adventure Sports")).toBeDefined();
    expect(policy.getByText("Jun 22, 2026 to Jul 1, 2026")).toBeDefined();
    const customer = await panel("Customer");
    expect(customer.getByText("aiko@example.com")).toBeDefined();
    expect(customer.getByText("CLM-0500")).toBeDefined();
  });

  it("says when the agent is working on it", async () => {
    stubBackend({
      "/api/claims/CLM-1003": { ...claim, status: "in_progress" },
    });
    open("/claims/CLM-1003");
    const decision = await panel("Decision");
    expect(decision.getByText(/agent is working on this claim/)).toBeDefined();
  });

  it("shows the decision with its reason and policy section", async () => {
    stubBackend({ "/api/claims/CLM-1003": held });
    open("/claims/CLM-1003");
    const decision = await panel("Decision");
    expect(decision.getByText("$3,750.00")).toBeDefined();
    expect(decision.getByText(/less the \$50.00 deductible/)).toBeDefined();
    expect(decision.getByText("Payment waits for sign-off")).toBeDefined();
    expect(
      await decision.findByText("Section 7: Emergency Medical"),
    ).toBeDefined();
    expect(decision.getByText("We pay for necessary treatment.")).toBeDefined();
  });

  it("shows who signed off the payment", async () => {
    stubBackend({ "/api/claims/CLM-1003": signedOff });
    open("/claims/CLM-1003");
    const decision = await panel("Decision");
    expect(decision.getByText("Paid")).toBeDefined();
    expect(decision.getByText(/signed off by Dana Whitfield/)).toBeDefined();
  });

  it("shows no payment on a declined claim", async () => {
    stubBackend({
      "/api/claims/CLM-1003": {
        ...held,
        status: "decided",
        decision: "decline",
      },
    });
    open("/claims/CLM-1003");
    const decision = await panel("Decision");
    expect(decision.getByText("Declined")).toBeDefined();
    expect(decision.queryByText("$3,750.00")).toBeNull();
  });

  it("says when there is no such claim", async () => {
    stubBackend();
    open("/claims/CLM-9999");
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toBe("There is no such record.");
  });
});

it("shows the agent's instructions, read only", async () => {
  stubBackend();
  open("/instructions");
  const instructions = await screen.findByRole("region", {
    name: "Instructions",
  });
  expect(within(instructions).getByText("Decide the claim.")).toBeDefined();
  expect(
    within(instructions).getByRole("cell", { name: "$500" }),
  ).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
  expect(screen.queryByRole("button")).toBeNull();
});
