const API_BASE = import.meta.env.VITE_API_BASE ?? "/api/v1";

let csrfToken: string | null = null;

export function setCsrfToken(t: string) {
  csrfToken = t;
}

export function getCsrfToken(): string | null {
  return csrfToken;
}

/** Fetch CSRF token + cookie before any mutating API calls (skipped when backend disables CSRF). */
export async function bootstrapAuth(): Promise<void> {
  try {
    const res = await fetch(`${API_BASE}/auth/csrf`, { credentials: "include" });
    if (!res.ok) return;
    const data = (await res.json()) as { csrf_token?: string };
    if (data.csrf_token) setCsrfToken(data.csrf_token);
  } catch {
    /* offline / CORS during static hosting */
  }
}

export { API_BASE };
