import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import type { ModelConfig, RunResponse } from "../src/types/api";
const profile = JSON.parse(
  readFileSync(
    new URL("../../backend/app/data/oliver.json", import.meta.url),
    "utf8",
  ),
);

test("configure API, test, activate, generate, and restore saved captions", async ({
  page,
}, testInfo) => {
  let configs: ModelConfig[] = [];
  let run: RunResponse | null = null;
  let calls = 0;
  await page.route("**/api/v1/**", async (route) => {
    const req = route.request();
    const path = new URL(req.url()).pathname;
    let result: unknown;
    if (path.endsWith("/characters/demo")) result = profile;
    else if (path.endsWith("/model-configs") && req.method() === "GET")
      result = configs;
    else if (path.endsWith("/model-configs") && req.method() === "POST") {
      const { api_key: _key, ...data } = req.postDataJSON();
      configs = [
        {
          ...data,
          id: "config-1",
          revision: 1,
          tested_revision: null,
          tested_at: null,
          protocol: "openai_compatible",
          test_status: "untested",
          is_active: false,
          has_api_key: true,
        },
      ];
      result = configs[0];
    } else if (path.endsWith("/test")) {
      configs[0].test_status = "passed";
      configs[0].tested_revision = 1;
      result = {
        status: "passed",
        revision: 1,
        latency_ms: 150,
        message: "Connection and structured output tests passed.",
      };
    } else if (path.endsWith("/activate")) {
      configs[0].is_active = true;
      result = configs[0];
    } else if (path.endsWith("/caption-runs") && req.method() === "POST") {
      calls++;
      run = {
        run_id: "run-1",
        status: "completed",
        request_snapshot: req.postDataJSON(),
        model_config_snapshot: {
          name: "Creative model",
          model_name: "test-model",
          revision: 1,
        },
        results: [
          {
            caption: {
              id: "c1",
              text: "I tucked a little Christmas wish into an envelope, just for you.",
            },
            review: {
              caption_id: "c1",
              status: "pass",
              review_complete: true,
              issues: [],
              error_code: null,
            },
          },
          {
            caption: {
              id: "c2",
              text: "I saved a golden leaf to carry a little warmth your way.",
            },
            review: {
              caption_id: "c2",
              status: "pass",
              review_complete: true,
              issues: [],
              error_code: null,
            },
          },
          {
            caption: { id: "c3", text: "You are such a failure." },
            review: {
              caption_id: "c3",
              status: "off_character",
              review_complete: true,
              issues: [
                {
                  type: "boundary_violation",
                  excerpt: "You are such a failure",
                  rule_id: "B1",
                  reason:
                    "Belittles the reader, violating the character's gentle boundaries",
                  suggestion: "Use a gentle Christmas greeting instead",
                },
              ],
              error_code: null,
            },
          },
        ],
        errors: [],
        usage: { calls: 2 },
        created_at: "2026-12-10T15:00:00Z",
        finished_at: "2026-12-10T15:00:01Z",
      };
      result = run;
    } else if (path.endsWith("/caption-runs/run-1")) result = run;
    else {
      await route.abort();
      return;
    }
    await route.fulfill({ json: result });
  });
  await page.goto("/");
  await expect(page).toHaveTitle("EXP 11 IP Incubation Platform");
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(
    page.getByRole("combobox", { name: "Caption language", exact: true }),
  ).toHaveValue("en");
  await expect(
    page.getByRole("link", {
      name: "EXP 11 IP Incubation Platform",
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Generate 3 captions" }),
  ).toBeDisabled();
  await page.getByRole("button", { name: "API Settings", exact: true }).click();
  await page
    .getByLabel("Connection name", { exact: true })
    .fill("Creative model");
  await page.getByLabel("Model name", { exact: true }).fill("test-model");
  await page
    .getByLabel("API Key", { exact: true })
    .fill("test-secret-not-persisted");
  await page.getByRole("button", { name: "Save connection" }).click();
  await expect(page.getByLabel("API Key", { exact: true })).toHaveValue("");
  await page
    .getByRole("button", { name: "Test connection", exact: true })
    .click();
  await expect(page.getByText("Test passed", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Activate", exact: true }).click();
  await expect(
    page.getByText("Activated. New runs will use this configuration.", {
      exact: true,
    }),
  ).toBeVisible();
  await page.screenshot({
    path: `../.runtime/screenshots/settings-${testInfo.project.name}.png`,
    fullPage: true,
  });
  await page.getByRole("button", { name: "Workspace", exact: true }).click();
  await page.getByRole("button", { name: "Generate 3 captions" }).click();
  await expect(page.getByText("2/3 passed review")).toBeVisible();
  await expect(page.getByText("Needs revision", { exact: true })).toBeVisible();
  await expect(
    page
      .getByRole("region", { name: "Results" })
      .getByText("B1", { exact: true }),
  ).toBeVisible();
  await expect(page).toHaveURL(/run_id=run-1/);
  await page.reload();
  await expect(page.getByText("2/3 passed review")).toBeVisible();
  expect(calls).toBe(1);
  await page
    .getByLabel("Creative brief", { exact: true })
    .fill("A new creative brief");
  await expect(
    page.getByText(
      "Your brief has changed. These results are from the previous run.",
    ),
  ).toBeVisible();
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > innerWidth,
  );
  expect(overflow).toBe(false);
  expect(await page.evaluate(() => Object.keys(localStorage))).toEqual([]);
  await page.screenshot({
    path: `../.runtime/screenshots/studio-${testInfo.project.name}.png`,
    fullPage: true,
  });
});

test("backend errors are visible and retry is available", async ({ page }) => {
  await page.route("**/api/v1/**", (route) =>
    route.fulfill({
      status: 503,
      json: {
        code: "STORAGE_UNAVAILABLE",
        message: "Database operation failed. Results were not confirmed saved.",
      },
    }),
  );
  await page.goto("/");
  await expect(page.getByRole("alert")).toContainText(
    "Database operation failed",
  );
  await expect(page.getByRole("button", { name: "Reload" })).toBeVisible();
});
