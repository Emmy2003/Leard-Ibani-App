import { API_URL, RemoteError, call, getToken, remote, setToken, setUnauthorizedHandler } from "./remote";
import { onSessionEnd, onSessionStart } from "./sync";
/*
  MOCK AUTH
  Demo only. It follows the same rules the real backend must enforce:
  - password rules, email and name validation
  - 4 wrong passwords lock the account (1 hour, then 2 hours on repeat)
  - one-time code (OTP) by email, text message or WhatsApp
  The real checks MUST run on the server too. Never trust the browser for security.
*/
import { OtpMethod, PROGRESS_RESET, Pending, User, getState, newId, setState } from "./store";

/* ---------- validation ---------- */
export const validateName = (v: string) => {
  const t = v.trim();
  if (t.length < 2) return "Enter your full name.";
  if (t.length > 60) return "Name is too long (60 characters at most).";
  if (!/^[\p{L}][\p{L}\s'.-]*$/u.test(t)) return "Use letters, spaces, hyphens or apostrophes only.";
  return "";
};
export const validatePreferredName = (v: string) => {
  const t = v.trim();
  if (!t) return "Tell us what to call you.";
  if (t.length > 30) return "Keep it to 30 characters or fewer.";
  if (!/^[\p{L}][\p{L}\s'.-]*$/u.test(t)) return "Use letters, spaces, hyphens or apostrophes only.";
  return "";
};
export const validateEmail = (v: string) => {
  const t = v.trim();
  if (!t) return "Enter your email address.";
  if (!/^[^\s@<>"'`\\]+@[^\s@<>"'`\\]+\.[^\s@<>"'`\\]{2,}$/.test(t) || t.length > 254) return "Enter a valid email address, like name@example.com.";
  return "";
};
export const validatePhone = (v: string) => {
  const d = v.replace(/[\s()-]/g, "");
  if (!d) return "Enter your phone number.";
  if (!/^\+?\d{7,15}$/.test(d)) return "Enter a valid phone number with country code, like +2348012345678.";
  return "";
};

export const PASSWORD_RULES: { id: string; label: string; test: (p: string) => boolean }[] = [
  { id: "len", label: "At least 8 characters", test: (p) => p.length >= 8 },
  { id: "upper", label: "One uppercase letter", test: (p) => /[A-Z]/.test(p) },
  { id: "lower", label: "One lowercase letter", test: (p) => /[a-z]/.test(p) },
  { id: "digit", label: "One number", test: (p) => /\d/.test(p) },
  { id: "special", label: "One special character", test: (p) => /[^A-Za-z0-9]/.test(p) },
];
export function validatePassword(p: string) {
  const results = PASSWORD_RULES.map((r) => ({ id: r.id, label: r.label, ok: r.test(p) }));
  return { ok: results.every((r) => r.ok), results, score: results.filter((r) => r.ok).length };
}

/* ---------- errors ---------- */
export class AuthError extends Error {
  code: string;
  until?: number;
  attemptsLeft?: number;
  constructor(code: string, message: string, extra: { until?: number; attemptsLeft?: number } = {}) {
    super(message);
    this.code = code;
    this.until = extra.until;
    this.attemptsLeft = extra.attemptsLeft;
  }
}

/* ---------- accounts and lockouts (browser storage, demo only) ---------- */
type Account = {
  name: string;
  salt: string;
  hash: string;
  verified: boolean;
  phone?: string;
  joinedAt: number;
  profile?: Partial<User>;
};
const ACCOUNTS_KEY = "learn-ibani:accounts:v2";
const LOCKS_KEY = "learn-ibani:locks:v1";

const read = <T,>(key: string, fallback: T): T => {
  try {
    return JSON.parse(localStorage.getItem(key) || "") as T;
  } catch {
    return fallback;
  }
};
const write = (key: string, value: unknown) => {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {}
};
const readAccounts = () => read<Record<string, Account>>(ACCOUNTS_KEY, {});
const writeAccounts = (a: Record<string, Account>) => write(ACCOUNTS_KEY, a);

type Lock = { fails: number; lockedUntil: number; lockCount: number };
const readLocks = () => read<Record<string, Lock>>(LOCKS_KEY, {});
const writeLocks = (l: Record<string, Lock>) => write(LOCKS_KEY, l);

export const MAX_ATTEMPTS = 4;
const HOUR = 3600_000;

/** Milliseconds left on a lockout for this email, or 0. */
export function lockRemaining(email: string): number {
  const lock = readLocks()[email.trim().toLowerCase()];
  return lock ? Math.max(0, lock.lockedUntil - Date.now()) : 0;
}

export function formatRemaining(ms: number): string {
  const total = Math.ceil(ms / 1000);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${m}:${pad(s)}`;
}

function lockedError(until: number) {
  return new AuthError(
    "locked",
    "Too many wrong passwords. For your security this account is locked. Come back when the timer ends and try again.",
    { until }
  );
}

async function hashPassword(password: string, salt: string): Promise<string> {
  const data = new TextEncoder().encode(`${salt}:${password}`);
  if (globalThis.crypto?.subtle) {
    const buf = await crypto.subtle.digest("SHA-256", data);
    return Array.from(new Uint8Array(buf))
      .map((b) => b.toString(16).padStart(2, "0"))
      .join("");
  }
  // Fallback for plain http on a phone: not secure, demo only.
  let h1 = 0xdeadbeef,
    h2 = 0x41c6ce57;
  for (const b of data) {
    h1 = Math.imul(h1 ^ b, 2654435761);
    h2 = Math.imul(h2 ^ b, 1597334677);
  }
  return (h1 >>> 0).toString(16) + (h2 >>> 0).toString(16);
}

const randomHex = (n: number) =>
  Array.from(crypto.getRandomValues(new Uint8Array(n)))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");

/* ---------- sign up, log in, log out ---------- */
export async function signUp(input: { name: string; email: string; password: string; confirm: string }): Promise<User> {
  const nameErr = validateName(input.name);
  if (nameErr) throw new AuthError("invalid", nameErr);
  const emailErr = validateEmail(input.email);
  if (emailErr) throw new AuthError("invalid", emailErr);
  if (!validatePassword(input.password).ok) throw new AuthError("invalid", "Your password does not meet all the rules.");
  if (input.password !== input.confirm) throw new AuthError("invalid", "The two passwords do not match.");

  const email = input.email.trim().toLowerCase();
  const wasGuest = !!getState().user?.guest; // a guest keeps their streak and coins when they sign up
  if (remote) {
    try {
      const u = startSession(await call<Session>("/api/auth/signup", { body: { name: input.name.trim(), email, password: input.password } }), !wasGuest);
      updateUser({ ageConfirmed: true });
      return { ...u, ageConfirmed: true };
    } catch (e) {
      toAuthError(e);
    }
  }
  const accounts = readAccounts();
  if (accounts[email]) throw new AuthError("exists", "An account with this email already exists. Try logging in.");

  const salt = randomHex(16);
  const joinedAt = Date.now();
  accounts[email] = {
    name: input.name.trim(),
    salt,
    hash: await hashPassword(input.password, salt),
    verified: false,
    joinedAt,
  };
  writeAccounts(accounts);

  const user: User = { name: input.name.trim(), email, guest: false, verified: false, joinedAt };
  setState(wasGuest ? { user, pending: null, welcomed: false } : { ...(PROGRESS_RESET as any), user, pending: null, notices: [], welcomed: false, toured: false });
  updateUser({ ageConfirmed: true });
  return { ...user, ageConfirmed: true };
}

// Attempts are processed one at a time, so firing many requests at once cannot beat the counter.
let loginChain: Promise<unknown> = Promise.resolve();
export function logIn(input: { email: string; password: string }): Promise<User> {
  const run = loginChain.then(() => doLogIn(input)).then((u) => {
    setState({ welcomeNext: u.preferredName ? "returning" : null }); // people with an existing profile get "Welcome, Name"
    return u;
  });
  loginChain = run.catch(() => undefined);
  return run;
}

async function doLogIn(input: { email: string; password: string }): Promise<User> {
  const email = input.email.trim().toLowerCase();
  const emailErr = validateEmail(email);
  if (emailErr) throw new AuthError("invalid", emailErr);
  if (!input.password) throw new AuthError("invalid", "Enter your password.");

  const locks = readLocks();
  const lock = locks[email] || { fails: 0, lockedUntil: 0, lockCount: 0 };
  const now = Date.now();
  if (lock.lockedUntil > now) throw lockedError(lock.lockedUntil);

  if (remote) {
    try {
      const user = startSession(await call<Session>("/api/auth/login", { body: { email, password: input.password } }), false);
      delete locks[email];
      writeLocks(locks);
      return user;
    } catch (e) {
      if (e instanceof RemoteError && e.status === 423 && e.retryAfter) {
        // remember the lock on this device only so the countdown shows; the server is what enforces it
        locks[email] = { fails: 0, lockCount: 1, lockedUntil: Date.now() + e.retryAfter * 1000 };
        writeLocks(locks);
        throw lockedError(locks[email].lockedUntil);
      }
      toAuthError(e);
    }
  }

  const account = readAccounts()[email];
  // Always do the same hashing work, so response time does not reveal whether the email exists.
  const attempt = await hashPassword(input.password, account ? account.salt : "no-such-account");
  const ok = !!account && attempt === account.hash;

  if (!ok) {
    lock.fails += 1;
    // Slow down guessing: each wrong try waits a little longer (0.5s, 1s, 1.5s).
    await new Promise((r) => setTimeout(r, Math.min(lock.fails, 3) * 500));
    if (lock.fails >= MAX_ATTEMPTS) {
      lock.lockCount += 1;
      lock.lockedUntil = now + (lock.lockCount >= 2 ? 2 : 1) * HOUR;
      lock.fails = 0;
      locks[email] = lock;
      writeLocks(locks);
      throw lockedError(lock.lockedUntil);
    }
    locks[email] = lock;
    writeLocks(locks);
    const left = MAX_ATTEMPTS - lock.fails;
    throw new AuthError(
      "wrong",
      `Incorrect email or password. ${left} ${left === 1 ? "attempt" : "attempts"} left before this account is locked.`,
      { attemptsLeft: left }
    );
  }

  delete locks[email];
  writeLocks(locks);
  const user: User = {
    name: account.name,
    email,
    phone: account.phone,
    guest: false,
    verified: account.verified,
    joinedAt: account.joinedAt,
    ...(account.profile || {}),
  };
  setState({ user, pending: null });
  return user;
}

export async function continueAsGuest(): Promise<User> {
  const user: User = { name: "Guest", email: "", guest: true, verified: true, joinedAt: Date.now() };
  setState({ user, pending: null });
  return user;
}

export function logOut() {
  const wasGuest = !!getState().user?.guest;
  if (remote && getToken()) call("/api/auth/logout", { method: "POST", auth: true }).catch(() => {}); // also ends the session on the server
  setToken(null);
  setState({ user: null, pending: null });
  onSessionEnd(wasGuest);
}

const PROFILE_FIELDS: (keyof User)[] = [
  "preferredName",
  "goal",
  "level",
  "dailyMinutes",
  "path",
  "avatar",
  "avatarColor",
  "bio",
  "country",
  "remindDaily",
  "notifyEmail",
  "ageConfirmed",
];

/** Save profile changes on this device and on the account. */
export function updateUser(patch: Partial<User>) {
  const current = getState().user;
  if (!current) return;
  const user = { ...current, ...patch };
  setState({ user });
  if (user.guest) return;
  if (remote) {
    const keys = ["name", "preferredName", "phone", "country", "bio", "goal", "level", "dailyMinutes", "path", "avatarColor", "remindDaily", "notifyEmail", "ageConfirmed"] as const;
    const body: Record<string, unknown> = {};
    for (const k of keys) if ((patch as any)[k] !== undefined) body[k] = (patch as any)[k];
    if (Object.keys(body).length) call("/api/me", { method: "PATCH", body, auth: true }).catch(() => {});
    return;
  }
  const accounts = readAccounts();
  const account = accounts[user.email];
  if (!account) return;
  account.name = user.name;
  account.phone = user.phone;
  account.profile = { ...(account.profile || {}) };
  for (const f of PROFILE_FIELDS) (account.profile as any)[f] = (user as any)[f];
  writeAccounts(accounts);
}

/** Where a signed-in learner should land next. */
export function routeFor(user: User): string {
  if (!user.guest && !user.verified) return "/verify";
  if (!user.preferredName) return "/name";
  if (!user.path) return "/path";
  if (user.path === "history") return "/stories";
  if (user.path === "video") return "/videos";
  return user.dailyMinutes ? "/home" : "/setup";
}

/* ---------- one-time codes (OTP) ---------- */
export const OTP_TTL_MS = 5 * 60_000;
export const OTP_RESEND_MS = 30_000;
export const OTP_MAX_ATTEMPTS = 5;

const randomCode = () => String(crypto.getRandomValues(new Uint32Array(1))[0] % 1_000_000).padStart(6, "0");

export function maskTarget(method: OtpMethod, target: string): string {
  if (method === "email") {
    const [name, domain] = target.split("@");
    return `${name.slice(0, 2)}${"*".repeat(Math.max(2, name.length - 2))}@${domain}`;
  }
  const d = target.replace(/[\s()-]/g, "");
  return `${d.slice(0, 4)}${"*".repeat(Math.max(3, d.length - 7))}${d.slice(-3)}`;
}

const OTP_SENDS_KEY = "learn-ibani:otp-sends:v1";
export const OTP_MAX_SENDS_PER_HOUR = 5;

/** Max 5 codes per target per hour. Stops someone requesting endless fresh codes to keep guessing. */
function checkSendLimit(target: string) {
  const now = Date.now();
  const all = read<Record<string, number[]>>(OTP_SENDS_KEY, {});
  const recent = (all[target] || []).filter((t) => now - t < HOUR);
  if (recent.length >= OTP_MAX_SENDS_PER_HOUR) {
    const mins = Math.ceil((recent[0] + HOUR - now) / 60000);
    throw new AuthError("limit", `Too many codes requested. Please try again in ${mins} ${mins === 1 ? "minute" : "minutes"}.`);
  }
  recent.push(now);
  all[target] = recent;
  write(OTP_SENDS_KEY, all);
}

function makePending(method: OtpMethod, target: string): Pending {
  checkSendLimit(target);
  const now = Date.now();
  return { method, target, code: randomCode(), expiresAt: now + OTP_TTL_MS, sentAt: now, attempts: 0 };
}

/** Demo: the code is stored and shown on screen. The real backend sends it by email, SMS or WhatsApp. */
async function remoteSend(method: OtpMethod, target: string): Promise<Pending> {
  const u = getState().user;
  if (!u) throw new AuthError("none", "Please log in again.");
  try {
    const r = await call<{ expiresIn: number }>("/api/auth/otp/send", { body: { email: u.email, purpose: "verify", method } });
    const now = Date.now();
    const pending: Pending = { method, target: method === "email" ? u.email : target, code: "", expiresAt: now + r.expiresIn * 1000, sentAt: now, attempts: 0 };
    setState({ pending });
    return pending;
  } catch (e) {
    toAuthError(e);
  }
}

export async function sendOtp(method: OtpMethod, target: string): Promise<Pending> {
  const err = method === "email" ? validateEmail(target) : validatePhone(target);
  if (err) throw new AuthError("invalid", err);
  const clean = method === "email" ? target.trim().toLowerCase() : target.replace(/[\s()-]/g, "");
  if (remote) return remoteSend(method, clean);
  const pending = makePending(method, clean);
  setState({ pending });
  return pending;
}

export async function resendOtp(): Promise<Pending> {
  const p = getState().pending;
  if (!p) throw new AuthError("none", "Choose where to send your code first.");
  if (remote) return remoteSend(p.method, p.target);
  const wait = p.sentAt + OTP_RESEND_MS - Date.now();
  if (wait > 0) throw new AuthError("wait", `Please wait ${Math.ceil(wait / 1000)} seconds before asking for another code.`);
  const pending = makePending(p.method, p.target);
  setState({ pending });
  return pending;
}

export function cancelOtp() {
  setState({ pending: null });
}

export async function verifyOtp(code: string): Promise<User> {
  const s = getState();
  const p = s.pending;
  if (!p || !s.user) throw new AuthError("none", "Choose where to send your code first.");
  if (!/^\d{6}$/.test(code)) throw new AuthError("invalid", "Enter all 6 digits.");
  if (remote) {
    try {
      const user = startSession(await call<Session>("/api/auth/otp/verify", { body: { email: s.user.email, code } }), false);
      setState((st) => ({
        notices: [{ id: newId(), kind: "welcome", title: "Welcome to Learn Ibani", body: "Your account is verified. Finish one lesson a day to build your streak.", at: Date.now(), read: false }, ...st.notices],
      }));
      return user;
    } catch (e) {
      if (e instanceof RemoteError && e.code === "invalid_code") throw new AuthError("wrong", e.message);
      toAuthError(e);
    }
  }
  if (Date.now() > p.expiresAt) throw new AuthError("expired", "This code has expired. Ask for a new one.");
  if (p.attempts >= OTP_MAX_ATTEMPTS) throw new AuthError("attempts", "Too many wrong codes. Ask for a new one.");
  if (code !== p.code) {
    const attempts = p.attempts + 1;
    setState({ pending: { ...p, attempts } });
    const left = OTP_MAX_ATTEMPTS - attempts;
    throw new AuthError("wrong", left > 0 ? `That code is not right. ${left} ${left === 1 ? "try" : "tries"} left.` : "Too many wrong codes. Ask for a new one.");
  }

  const user: User = { ...s.user, verified: true, phone: p.method === "email" ? s.user.phone : p.target };
  const accounts = readAccounts();
  if (accounts[user.email]) {
    accounts[user.email].verified = true;
    accounts[user.email].phone = user.phone;
    writeAccounts(accounts);
  }
  setState((st) => ({
    user,
    pending: null,
    notices: [
      {
        id: newId(),
        kind: "welcome",
        title: "Welcome to Learn Ibani",
        body: "Your account is verified. Finish one lesson a day to build your streak.",
        at: Date.now(),
        read: false,
      },
      ...st.notices,
    ],
  }));
  return user;
}


/* ---------- forgot password (demo: code is shown on screen) ---------- */
const RESET_KEY = "learn-ibani:reset:v1";
type Reset = { email: string; code: string; expiresAt: number; sentAt: number; attempts: number };

/** Same answer whether or not the email has an account, so nobody can use this to find accounts. */
export async function requestReset(emailRaw: string): Promise<{ code: string }> {
  const email = emailRaw.trim().toLowerCase();
  const err = validateEmail(email);
  if (err) throw new AuthError("invalid", err);
  if (remote) {
    try {
      await call("/api/auth/password/forgot", { body: { email } });
      return { code: "" };
    } catch (e) {
      toAuthError(e);
    }
  }
  const prev = read<Reset | null>(RESET_KEY, null);
  if (prev && prev.email === email && Date.now() < prev.sentAt + OTP_RESEND_MS)
    throw new AuthError("wait", `Please wait ${Math.ceil((prev.sentAt + OTP_RESEND_MS - Date.now()) / 1000)} seconds before asking again.`);
  checkSendLimit(email);
  const now = Date.now();
  const r: Reset = { email, code: randomCode(), expiresAt: now + OTP_TTL_MS, sentAt: now, attempts: 0 };
  write(RESET_KEY, r);
  return { code: r.code };
}

export async function resetPassword(input: { email: string; code: string; password: string; confirm: string }): Promise<void> {
  const email = input.email.trim().toLowerCase();
  if (remote) {
    if (!/^\d{6}$/.test(input.code)) throw new AuthError("invalid", "Enter all 6 digits.");
    if (!validatePassword(input.password).ok) throw new AuthError("invalid", "Your new password does not meet all the rules.");
    if (input.password !== input.confirm) throw new AuthError("invalid", "The two passwords do not match.");
    try {
      await call("/api/auth/password/reset", { body: { email, code: input.code, password: input.password } });
      const locks = readLocks();
      delete locks[email]; // the server cleared the lock, so clear the countdown shown on this device
      writeLocks(locks);
      return;
    } catch (e) {
      if (e instanceof RemoteError && e.code === "invalid_code") throw new AuthError("wrong", e.message);
      toAuthError(e);
    }
  }
  const r = read<Reset | null>(RESET_KEY, null);
  const bad = new AuthError("wrong", "That code is not right or has expired. Ask for a new one.");
  if (!r || r.email !== email || Date.now() > r.expiresAt || r.attempts >= OTP_MAX_ATTEMPTS) throw bad;
  if (!/^\d{6}$/.test(input.code)) throw new AuthError("invalid", "Enter all 6 digits.");
  if (!validatePassword(input.password).ok) throw new AuthError("invalid", "Your new password does not meet all the rules.");
  if (input.password !== input.confirm) throw new AuthError("invalid", "The two passwords do not match.");
  if (input.code !== r.code) {
    write(RESET_KEY, { ...r, attempts: r.attempts + 1 });
    throw bad;
  }
  const accounts = readAccounts();
  const account = accounts[email];
  if (account) {
    account.salt = randomHex(16);
    account.hash = await hashPassword(input.password, account.salt);
    writeAccounts(accounts);
    const locks = readLocks();
    delete locks[email];
    writeLocks(locks);
  }
  try {
    localStorage.removeItem(RESET_KEY);
  } catch {}
}


/* ---------- real backend helpers (used only when VITE_API_URL is set) ---------- */
type Session = { token: string; user: Record<string, any> };

function fromApi(u: Record<string, any>): User {
  const { id: _id, ...rest } = u;
  return { guest: false, ...rest } as User;
}

function startSession(r: Session, fresh: boolean): User {
  setToken(r.token);
  const user = fromApi(r.user);
  if (fresh) setState({ ...(PROGRESS_RESET as any), user, pending: null, notices: [], welcomed: false, toured: false });
  else setState({ user, pending: null });
  if (user.verified) onSessionStart(); // fetch this account's lessons and progress
  return user;
}

// If the server stops accepting the saved login (12 hour limit, or the password was changed on another device), sign out cleanly.
setUnauthorizedHandler(() => {
  setToken(null);
  const wasGuest = !!getState().user?.guest;
  setState({ user: null, pending: null });
  onSessionEnd(wasGuest);
});

function toAuthError(e: unknown): never {
  if (e instanceof RemoteError) {
    const until = e.retryAfter ? Date.now() + e.retryAfter * 1000 : undefined;
    throw new AuthError(e.code, e.message, { until, attemptsLeft: e.attemptsLeft });
  }
  throw e;
}


/** Backend mode: on app start, make sure the saved login is still valid (12 hour sessions, password resets end them). */
export async function validateSession(): Promise<void> {
  const u = getState().user;
  if (!remote || !u || u.guest) return;
  try {
    const me = await call<Record<string, any>>("/api/me", { auth: true });
    setState((s) => ({ user: s.user ? { ...s.user, ...fromApi(me) } : s.user }));
  } catch (e) {
    if (e instanceof RemoteError && e.status === 401) {
      setToken(null);
      setState({ user: null, pending: null });
    }
    // any other error (for example no internet): keep the session
  }
}


/* ---------- social sign in (needs the backend and provider keys) ---------- */
export type Provider = "google" | "facebook" | "linkedin";
export const SOCIAL_AVAILABLE = remote;

export async function getProviders(): Promise<Record<Provider, boolean>> {
  const off = { google: false, facebook: false, linkedin: false };
  if (!remote) return off;
  try {
    return { ...off, ...(await call<Record<Provider, boolean>>("/api/auth/providers")) };
  } catch {
    return off;
  }
}

/** Sends the browser to the provider. The provider sends it back to /auth/callback. */
export function startSocialLogin(provider: Provider) {
  window.location.href = `${API_URL}/api/auth/oauth/${provider}/start`;
}

/** Swaps the one-time code from /auth/callback for a session. */
export async function exchangeSocialCode(code: string): Promise<User> {
  try {
    return startSession(await call<Session>("/api/auth/oauth/exchange", { body: { code } }), false);
  } catch (e) {
    toAuthError(e);
  }
}


/* ---------- account settings ---------- */
export async function changePassword(input: { current: string; password: string; confirm: string }): Promise<void> {
  const u = getState().user;
  if (!u || u.guest) throw new AuthError("guest", "Create an account first.");
  if (!input.current) throw new AuthError("invalid", "Enter your current password.");
  if (!validatePassword(input.password).ok) throw new AuthError("invalid", "Your new password does not meet all the rules.");
  if (input.password !== input.confirm) throw new AuthError("invalid", "The two passwords do not match.");
  if (input.password === input.current) throw new AuthError("same", "Choose a password you have not used just now.");
  if (remote) {
    try {
      startSession(await call<Session>("/api/me/password", { body: { current: input.current, password: input.password }, auth: true }), false);
      return;
    } catch (e) {
      if (e instanceof RemoteError && e.code === "wrong_password") throw new AuthError("wrong", e.message);
      toAuthError(e);
    }
  }
  const accounts = readAccounts();
  const account = accounts[u.email];
  if (!account || (await hashPassword(input.current, account.salt)) !== account.hash) throw new AuthError("wrong", "That password is not right.");
  account.salt = randomHex(16);
  account.hash = await hashPassword(input.password, account.salt);
  writeAccounts(accounts);
}

/** Deletes the account and everything saved for it on this device. Asks for the password first. */
export async function deleteAccount(password: string): Promise<void> {
  const u = getState().user;
  if (!u || u.guest) return;
  if (!password) throw new AuthError("invalid", "Enter your password to confirm.");
  if (remote) {
    try {
      await call("/api/me/delete", { body: { password }, auth: true });
    } catch (e) {
      if (e instanceof RemoteError && e.code === "wrong_password") throw new AuthError("wrong", e.message);
      toAuthError(e);
    }
  } else {
    const accounts = readAccounts();
    const account = accounts[u.email];
    if (!account || (await hashPassword(password, account.salt)) !== account.hash) throw new AuthError("wrong", "That password is not right.");
    delete accounts[u.email];
    writeAccounts(accounts);
  }
  setToken(null);
  setState({ ...(PROGRESS_RESET as any), user: null, pending: null, notices: [], welcomed: false, toured: false });
  onSessionEnd(true);
}

/** Everything we hold about the person (the account) plus the progress saved on this device. */
export async function exportMyData(): Promise<Record<string, unknown>> {
  const s = getState();
  if (!s.user || s.user.guest) throw new AuthError("guest", "Create an account first.");
  const device = {
    streak: s.streak, longestStreak: s.longestStreak, coins: s.coins, bait: s.bait, activeDays: s.activeDays,
    completedLessons: s.completedLessons, wordsLearned: s.wordsLearned, storiesDone: s.storiesDone, gameBest: s.gameBest,
  };
  if (remote) {
    try {
      return { ...(await call<Record<string, unknown>>("/api/me/export", { auth: true })), progressOnThisDevice: device };
    } catch (e) {
      toAuthError(e);
    }
  }
  const { user } = s;
  return { exportedAt: Date.now(), account: user, progressOnThisDevice: device, reports: read("learn-ibani:reports", []) };
}

/** "Report a mistake". Saved on the account when the backend is on; otherwise kept on this device. */
export async function reportMistake(page: string, message: string): Promise<void> {
  const text = message.replace(/\s+/g, " ").trim();
  if (text.length < 5) throw new AuthError("invalid", "Tell us a little more about the mistake.");
  if (remote && !getState().user?.guest) {
    try {
      await call("/api/reports", { body: { page, message: text }, auth: true });
      return;
    } catch (e) {
      toAuthError(e);
    }
  }
  const list = read<{ page: string; message: string; at: number }[]>("learn-ibani:reports", []);
  write("learn-ibani:reports", [...list, { page: page.slice(0, 120), message: text.slice(0, 1000), at: Date.now() }].slice(-50));
}
