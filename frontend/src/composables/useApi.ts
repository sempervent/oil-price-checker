import { getCsrfToken } from "../authContext";

const API_BASE = import.meta.env.VITE_API_BASE ?? "/api/v1";

function withCsrf(method: string, init: RequestInit): RequestInit {
  const m = method.toUpperCase();
  if (!["POST", "PATCH", "PUT", "DELETE"].includes(m)) return init;
  const t = getCsrfToken();
  if (!t) return init;
  const headers = new Headers(init.headers);
  headers.set("X-CSRF-Token", t);
  return { ...init, headers };
}

/** Access token lives only in memory (Pinia session store), not localStorage. */
export function useApi() {
  async function getAuthHeader(): Promise<Record<string, string>> {
    const { useSessionStore } = await import("../stores/session");
    const session = useSessionStore();
    const t = session.token;
    return t ? { Authorization: `Bearer ${t}` } : {};
  }

  async function request<T>(path: string, init: RequestInit = {}, retried = false): Promise<T> {
    const method = init.method ?? "GET";
    const auth = await getAuthHeader();
    const headers: Record<string, string> = {
      Accept: "application/json",
      ...auth,
      ...(init.headers as Record<string, string> | undefined),
    };
    if (init.body && typeof init.body === "string" && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    const merged = withCsrf(method, { ...init, headers, credentials: "include" });
    const res = await fetch(`${API_BASE}${path}`, merged);
    if (res.status === 401 && !retried && path !== "/auth/refresh" && path !== "/auth/login") {
      const { useSessionStore } = await import("../stores/session");
      const session = useSessionStore();
      const ok = await session.trySilentRefresh();
      if (ok) return request<T>(path, init, true);
    }
    if (!res.ok) {
      const text = await res.text();
      throw new Error(text || res.statusText);
    }
    if (res.status === 204) return undefined as T;
    return (await res.json()) as T;
  }

  return {
    get: <T>(path: string) => request<T>(path),
    post: <T>(path: string, body: unknown) =>
      request<T>(path, { method: "POST", body: JSON.stringify(body) }),
    patch: <T>(path: string, body: unknown) =>
      request<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
    delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
  };
}
