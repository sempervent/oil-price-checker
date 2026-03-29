import { defineStore } from "pinia";
import { ref } from "vue";
import { API_BASE, getCsrfToken } from "../authContext";
import { useApi } from "../composables/useApi";

export type UserPublic = {
  id: number;
  email: string;
  full_name: string | null;
  role: "admin" | "user";
  approval_status: "pending" | "approved" | "rejected";
};

export const useSessionStore = defineStore("session", () => {
  const token = ref<string | null>(null);
  const user = ref<UserPublic | null>(null);

  async function trySilentRefresh(): Promise<boolean> {
    const headers: Record<string, string> = {
      Accept: "application/json",
      "Content-Type": "application/json",
    };
    const csrf = getCsrfToken();
    if (csrf) headers["X-CSRF-Token"] = csrf;
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      credentials: "include",
      headers,
      body: "{}",
    });
    if (!res.ok) return false;
    const data = (await res.json()) as { access_token?: string };
    if (!data.access_token) return false;
    token.value = data.access_token;
    return true;
  }

  async function loadMe() {
    const api = useApi();
    user.value = await api.get<UserPublic>("/auth/me");
  }

  async function login(email: string, password: string) {
    const csrf = getCsrfToken();
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      Accept: "application/json",
    };
    if (csrf) headers["X-CSRF-Token"] = csrf;
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      credentials: "include",
      headers,
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      const text = await res.text();
      throw new Error(text || res.statusText);
    }
    const data = (await res.json()) as {
      access_token: string;
      expires_in: number;
    };
    token.value = data.access_token;
    await loadMe();
  }

  async function logout() {
    const api = useApi();
    try {
      await api.post("/auth/logout", {});
    } catch {
      /* ignore */
    }
    token.value = null;
    user.value = null;
  }

  return { token, user, trySilentRefresh, loadMe, login, logout };
});
