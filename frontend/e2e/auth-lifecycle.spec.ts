import { test, expect } from "@playwright/test";

const adminEmail = process.env.E2E_ADMIN_EMAIL ?? "admin@example.com";
const adminPassword = process.env.E2E_ADMIN_PASSWORD ?? "ChangeMeAdmin!123";

test.describe("signup → admin approval → dashboard", () => {
  test("full lifecycle", async ({ page }) => {
    const uid = Date.now();
    const userEmail = `e2e_user_${uid}@example.com`;
    const userPassword = "E2eUser1!x";

    await page.goto("/signup");
    await page.locator('input[type="email"]').fill(userEmail);
    await page.locator('input[type="password"]').fill(userPassword);
    await page.getByRole("button", { name: "Submit" }).click();
    await expect(page.getByRole("heading", { name: /pending approval/i })).toBeVisible();

    await page.goto("/login");
    await page.locator('input[type="email"]').fill(adminEmail);
    await page.locator('input[type="password"]').fill(adminPassword);
    await page.getByRole("button", { name: /sign in/i }).click();

    await page.goto("/admin");
    const row = page.getByRole("row", { name: userEmail });
    await expect(row).toBeVisible({ timeout: 15_000 });
    await row.getByRole("button", { name: "Approve" }).click();
    await expect(page.getByRole("row", { name: userEmail })).toHaveCount(0);

    await page.getByRole("button", { name: "Logout" }).click();
    await page.goto("/login");
    await page.locator('input[type="email"]').fill(userEmail);
    await page.locator('input[type="password"]').fill(userPassword);
    await page.getByRole("button", { name: /sign in/i }).click();

    await expect(page).toHaveURL(/\//);
    await expect(page.getByText("U.S. gasoline")).toBeVisible({ timeout: 20_000 });
  });
});
