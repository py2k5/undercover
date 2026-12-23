import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  within,
} from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { claim, held, makeSteps, signedOff, stubBackend } from "./fixtures";

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));

async function open(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
  await pass(0);
}

const region = (name: string) => within(screen.getByRole("region", { name }));

const PATH = "/api/claims/CLM-1003";

describe("refreshing", () => {
  it("updates the queue every 2 seconds", async () => {
    const { replies } = stubBackend();
    await open("/");
    expect(screen.getAllByText("Waiting")).toHaveLength(2);
    replies["/api/claims"] = [{ ...claim, status: "in_progress" }];
    await pass(1900);
    expect(screen.getAllByText("Waiting")).toHaveLength(2);
    await pass(200);
    expect(screen.getAllByText("In progress")).toHaveLength(2);
  });

  it("updates an open claim every second, through to its payment", async () => {
    const { replies } = stubBackend();
    await open("/claims/CLM-1003");
    expect(region("Decision").getByText(/No decision yet/)).toBeDefined();
    const paidLater = { ...held, status: "decided", payout: 420 };
    replies[PATH] = paidLater;
    await pass(1000);
    expect(region("Decision").getByText("Not paid")).toBeDefined();
    replies[PATH] = {
      ...paidLater,
      paid_amount: 420,
      paid_at: held.decided_at,
    };
    await pass(1000);
    expect(region("Decision").getByText("Paid")).toBeDefined();
  });

  it("keeps the last data when the backend stops, and recovers", async () => {
    const { fetch } = stubBackend();
    await open("/");
    fetch.mockRejectedValueOnce(new Error("offline"));
    await pass(2000);
    expect(screen.getByRole("alert")).toBeDefined();
    expect(screen.getByText("Aiko Tanaka")).toBeDefined();
    await pass(2000);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("stops when the page closes", async () => {
    const { fetch } = stubBackend();
    await open("/");
    cleanup();
    await pass(10_000);
    expect(fetch).toHaveBeenCalledTimes(1);
  });
});

describe("the agent's activity", () => {
  const labels = () =>
    region("Agent activity")
      .queryAllByRole("listitem")
      .map((item) => item.querySelector("summary span")?.textContent);

  it("fills in as the agent works", async () => {
    const { replies } = stubBackend();
    await open("/claims/CLM-1003");
    expect(region("Agent activity").getByText("Nothing yet.")).toBeDefined();
    replies[`${PATH}/steps`] = makeSteps(
      ["tool_call", "read_claim", "{}"],
      ["tool_call", "read_policy", "{}"],
      ["tool_result", "read_claim", '{"claim_id":"CLM-1003"}'],
    );
    await pass(1000);
    expect(labels()).toEqual(["Reading the policy", "Read the claim"]);
    expect(
      region("Agent activity").getByText(/"claim_id": "CLM-1003"/),
    ).toBeDefined();
  });

  it("shows a blocked payment and the agent's message", async () => {
    stubBackend({
      [PATH]: held,
      [`${PATH}/steps`]: makeSteps(
        ["tool_call", "pay_claim", '{"amount":3750}'],
        ["tool_error", "pay_claim", "A handler signs it off."],
        ["tool_result", "some_new_tool", "Done."],
        ["message", "agent", "This claim needs a handler."],
      ),
    });
    await open("/claims/CLM-1003");
    expect(labels()).toEqual([
      "Payment blocked",
      "Some new tool",
      "Message from the agent",
    ]);
  });
});

describe("sign-off", () => {
  const button = () =>
    screen.getByRole("button", { name: "Sign off and pay $3,750.00" });
  const choose = (value: string) =>
    fireEvent.change(screen.getByLabelText("Handler"), { target: { value } });

  it("pays once a handler is chosen", async () => {
    const { fetch, replies } = stubBackend({
      [PATH]: held,
      [`${PATH}/sign-off`]: signedOff,
    });
    await open("/claims/CLM-1003");
    expect(button()).toHaveProperty("disabled", true);
    choose("HND-01");
    expect(button()).toHaveProperty("disabled", false);
    fireEvent.click(button());
    expect(button()).toHaveProperty("disabled", true);
    expect(fetch).toHaveBeenCalledWith(
      `${PATH}/sign-off`,
      expect.objectContaining({
        method: "POST",
        body: '{"handler_id":"HND-01"}',
      }),
    );
    replies[PATH] = signedOff;
    await pass(1000);
    expect(screen.queryByRole("form", { name: "Sign-off" })).toBeNull();
    expect(screen.getByText(/signed off by Dana Whitfield/)).toBeDefined();
  });

  it("shows why it was refused, and can be tried again", async () => {
    stubBackend({ [PATH]: held });
    await open("/claims/CLM-1003");
    choose("HND-02");
    fireEvent.click(button());
    await pass(0);
    expect(screen.getByRole("alert").textContent).toBe(
      "There is no such record.",
    );
    expect(button()).toHaveProperty("disabled", false);
  });

  it("is only offered on a claim that waits for it", async () => {
    stubBackend({ [PATH]: { ...held, status: "decided", payout: 420 } });
    await open("/claims/CLM-1003");
    expect(screen.queryByRole("form", { name: "Sign-off" })).toBeNull();
  });
});
