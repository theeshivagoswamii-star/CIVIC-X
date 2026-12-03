const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export function getApiBase(): string {
  return API_BASE;
}

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("civicx_access_token");
}

export function setStoredTokens(access: string, refresh: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem("civicx_access_token", access);
  localStorage.setItem("civicx_refresh_token", refresh);
}

export function clearStoredTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("civicx_access_token");
  localStorage.removeItem("civicx_refresh_token");
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  authRequired = false
): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  } else if (authRequired) {
    throw new Error("Authentication required. Please sign in.");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      message = err.detail || JSON.stringify(err);
    } catch {
      // ignore parse failure
    }
    throw new Error(message);
  }

  if (res.status === 204) return {} as T;
  return (await res.json()) as T;
}

