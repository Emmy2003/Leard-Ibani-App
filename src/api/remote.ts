/*
  REAL BACKEND (optional)
  Set VITE_API_URL (for example http://localhost:8000 in .env.local) and the app talks to the Python API
  for accounts, log in, lockout, email codes and password reset. Leave it empty and the browser demo is used.
*/
export const API_URL: string = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") || "";
export const remote = API_URL !== "";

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

export async function call<T>(path: string, opts: { method?: string; body?: unknown; auth?: boolean } = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(API_URL + path, {
      method: opts.method || (opts.body ? "POST" : "GET"),
      headers: { "Content-Type": "application/json", ...(opts.auth ? { Authorization: `Bearer ${getToken()}` } : {}) },
      body: opts.body ? JSON.stringify(opts.body) : undefined,
    });
  } catch {
    throw new RemoteError(0, "network", "Cannot reach the server. Check your internet connection and try again.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const e = data?.error;
    if (e) throw new RemoteError(res.status, e.code, e.message, e.retryAfter ?? undefined, e.attemptsLeft ?? undefined);
    // FastAPI's own validation errors
    throw new RemoteError(res.status, "invalid", res.status === 422 ? "Please check what you entered." : "Something went wrong. Please try again.");
  }
  return data as T;
}
