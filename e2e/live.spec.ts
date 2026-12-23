import { type APIRequestContext, expect, test } from "@playwright/test";

/** Acts as the agent, by calling the operations its tools call. */
function agentOn(claimId: string, request: APIRequestContext) {
  const post = async (operation: string, data?: object) => {
    const path = `/api/claims/${claimId}/${operation}`;
    expect((await request.post(path, { data })).ok()).toBe(true);
  };
  return {
    start: () => post("start"),
    step: (kind: string, name: string, content: string) =>
      post("steps", { thread_id: "e2e", kind, name, content }),
    approve: (payout: number) =>
      post("decision", {
        decision: "approve",
        payout,
        reason: "The wording covers this claim.",
        policy_section: 5,
      }),
    pay: (amount: number) => post("payment", { amount }),
  };
}

test("a claim updates while the agent works on it", async ({
  page,
  request,
}) => {
  const agent = agentOn("CLM-1002", request);
  await page.goto("/claims/CLM-1002");
  const decision = page.getByRole("region", { name: "Decision" });
  const activity = page.getByRole("region", { name: "Agent activity" });
  await expect(decision).toContainText("No decision yet");

  await agent.start();
  await expect(decision).toContainText("The agent is working on this claim");
  await agent.step("tool_call", "read_policy", "{}");
  await expect(activity).toContainText("Reading the policy");
  await agent.step("tool_result", "read_policy", '{"policy_id":"POL-2002"}');
  await expect(activity).toContainText("Read the policy");
  await activity.getByText("Read the policy").click();
  await expect(activity.getByText('"policy_id": "POL-2002"')).toBeVisible();

  await agent.approve(420);
  await expect(decision).toContainText("Approved$420.00");
  await expect(decision).toContainText("Not paid");
  await agent.pay(420);
  await expect(decision.getByText("Paid", { exact: true })).toBeVisible();
  await expect(page.getByRole("form", { name: "Sign-off" })).toHaveCount(0);
});

test("a handler signs off a payout over the limit", async ({
  page,
  request,
}) => {
  const agent = agentOn("CLM-1016", request);
  await agent.start();
  await agent.approve(2500);

  await page.goto("/claims/CLM-1016");
  const button = page.getByRole("button", { name: "Sign off and pay" });
  await expect(button).toHaveText("Sign off and pay $2,500.00");
  await expect(button).toBeDisabled();
  await page.getByLabel("Handler").selectOption("Dana Whitfield");
  await button.click();

  const decision = page.getByRole("region", { name: "Decision" });
  await expect(decision).toContainText("signed off by Dana Whitfield");
  await expect(decision.getByText("Paid", { exact: true })).toBeVisible();
  await expect(button).toHaveCount(0);
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();
});
