import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  // Traefik ingress (ops/docker-compose.yml). Override: PLAYWRIGHT_BASE_URL=http://localhost:8080 npx playwright test
  use: { baseURL: process.env.PLAYWRIGHT_BASE_URL ?? "http://localhost:9567" },
  webServer: {
    command: "echo 'Start stack: cd ops && docker compose up --build'",
    port: Number(process.env.PLAYWRIGHT_PORT ?? "9567"),
    reuseExistingServer: true,
  },
});
