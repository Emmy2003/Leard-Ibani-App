/*
  THE BACKEND CONNECTION
  One small fetch wrapper that every API call goes through.

  VITE_API_URL (in .env.local, or the host's environment settings):
    http://localhost:8000   the Python API on its own address
    /                       the API on the same address as the app (nginx sends /api to it)
    (empty)                 no server: the app runs as a browser-only demo
*/
const RAW = (import.meta.env.VITE_API_URL as string | undefined)?.trim() ?? "";
export const API_URL: string = RAW === "/" || RAW === "same-origin" ? "" : RAW.replace(/\/+$/, "");
export const remote = RAW !== "";

const TOKEN_KEY = "learn-ibani:token";
export const getToken = (): string => {
  try {
    return localStorage.getItem(TOKEN_KEY) || "";
  } catch {
    return "";
  }
};
export const setToken = (t: string | null) => {
  try {
    t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY);
  } catch {}
};

export class RemoteError extends Error {
  constructor(public status: number, public code: string, message: string, public retryAfter?: number, public attemptsLeft?: number) {
    super(message);
  }
}

/** Called when the server says the saved login is no longer valid (expired, or the password was changed elsewhere). */
let onUnauthorized: (() => void) | null = null;
export const setUnauthorizedHandler = (fn: (() => void) | null) => {
  onUnauthorized = fn;
};

type CallOptions = { method?: string; body?: unknown; auth?: boolean; signal?: AbortSignal; timeoutMs?: number };

export async function call<T>(path: string, opts: CallOptions = {}): Promise<T> {
  const { body, auth, signal, timeoutMs = 15_000 } = opts;
  const headers: Record<string, string> = { Accept: "application/json" };
  // Only send a Content-Type when there is a body: a plain GET then needs no CORS pre-flight round trip.
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = auth ? getToken() : "";
  if (token) headers.Authorization = `Bearer ${token}`;

  // A request that never answers must not hang the screen forever.
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  signal?.addEventListener("abort", () => controller.abort(), { once: true });

  let res: Response;
  try {
    res = await fetch(API_URL + path, {
      method: opts.method || (body !== undefined ? "POST" : "GET"),
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
  } catch {
    throw new RemoteError(0, "network", "Cannot reach the server. Check your internet connection and try again.");
  } finally {
    clearTimeout(timer);
  }

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    if (res.status === 401 && token) onUnauthorized?.();
    const e = data?.error;
    if (e) throw new RemoteError(res.status, e.code, e.message, e.retryAfter ?? undefined, e.attemptsLeft ?? undefined);
    // FastAPI's own validation errors, or a proxy error page that is not JSON
    throw new RemoteError(res.status, "invalid", res.status === 422 ? "Please check what you entered." : "Something went wrong. Please try again.");
  }
  return data as T;
}
