import { expect, test } from "@playwright/test";

test("a handler opens a claim from the queue", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("row")).toHaveCount(26);
  await page.getByRole("link", { name: "CLM-1001" }).click();
  await expect(page).toHaveURL("/claims/CLM-1001");
  await expect(page.getByText("My flight home from Rome")).toBeVisible();
  await expect(
    page.getByRole("cell", { name: "Airport hotel, one night" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Meridian Air cancellation notice" }),
  ).toBeVisible();
  await expect(page.getByText("UnderCover Premium")).toBeVisible();
  await expect(
    page.getByText("Checked bag arrived 30 hours late in Lisbon"),
  ).toBeVisible();
});

test("the agent's instructions are read only", async ({ page, request }) => {
  await page.goto("/instructions");
  const instructions = page.getByRole("region", { name: "Instructions" });
  await expect(instructions).toContainText("You are the UnderCover Agent");
  await expect(instructions).toContainText("How we work out your payment");
  await expect(page.locator("input, textarea, select, button")).toHaveCount(0);

  // Every word the agent gets is on the page.
  const response = await request.get("/api/agent/instructions");
  const { text } = (await response.json()) as { text: string };
  const words = (value: string) => value.match(/[\p{L}\p{N}$,.']+/gu) ?? [];
  const listNumber = /^\d+\. /gm;
  expect(words(await instructions.innerText())).toEqual(
    words(text.replaceAll(listNumber, "")),
  );
});
