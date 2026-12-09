/*
  APP STATE (mock backend storage).
  Everything lives in localStorage on this device. When the Python backend is
  ready, the functions in auth.ts and progress.ts become fetch() calls and this
  file shrinks to a small cache.
*/
import { useSyncExternalStore } from "react";

export type PathChoice = "history" | "language" | "video";
export type OtpMethod = "email";

export type User = {
  name: string;
  preferredName?: string;
  email: string;
  phone?: string;
  guest: boolean;
  verified: boolean;
  goal?: string;
  level?: string;
  dailyMinutes?: number;
  path?: PathChoice;
  avatar?: string;
  avatarColor?: string;
  bio?: string;
  country?: string;
  ageConfirmed?: boolean;
  remindDaily?: boolean;
  notifyEmail?: boolean;
  joinedAt?: number;
};

export type Notice = {
  id: string;
  title: string;
  body: string;
  at: number;
  read: boolean;
  kind: "welcome" | "streak" | "lesson" | "info" | "badge" | "reminder";
};

export type Pending = {
  method: OtpMethod;
  target: string;
  code: string;
  expiresAt: number;
  sentAt: number;
  attempts: number;
};

export type Video = {
  id: string;
  title: string;
  category: string;
  channel: string;
  youtubeId: string;
  duration: string;
  views: string;
  published: string;
  description: string;
  custom?: boolean;
};

export type AppState = {
  user: User | null;
  pending: Pending | null;
  streak: number;
  longestStreak: number;
  lastActiveDate: string | null;
  activeDays: string[];
  coins: number;
  bait: number;
  minutesToday: number;
  minutesDate: string | null;
  completedLessons: string[];
  wordsLearned: string[];
  gameBest: Record<string, number>;
  storiesDone: string[];
  badgesSeen: string[];
  storyBest: Record<string, number>;
  /** Words the learner got wrong, with how many times in a row they are still owed. Games bring these back first. */
  missed: Record<string, number>;
  notices: Notice[];
  lastReminder: string | null;
  welcomed: boolean;
  toured: boolean;
  welcomeNext: "new" | "returning" | null;
  customVideos: Video[];
  wordOfDayDate: string | null;
  wordOfDayId: string | null;
  wordOfDaySeen: string[];
};

export const PROGRESS_RESET: Partial<AppState> = {
  streak: 0,
  longestStreak: 0,
  lastActiveDate: null,
  activeDays: [],
  coins: 0,
  bait: 3,
  minutesToday: 0,
  minutesDate: null,
  completedLessons: [],
  wordsLearned: [],
  gameBest: {},
  storiesDone: [],
  badgesSeen: [],
  storyBest: {},
  missed: {},
  lastReminder: null,
};

const initial: AppState = {
  user: null,
  pending: null,
  notices: [],
  welcomed: false,
  toured: false,
  welcomeNext: null,
  customVideos: [],
  wordOfDayDate: null,
  wordOfDayId: null,
  wordOfDaySeen: [],
  ...(PROGRESS_RESET as any),
};

const STATE_KEY = "learn-ibani:state:v2";

function load(): AppState {
  try {
    const raw = localStorage.getItem(STATE_KEY);
    if (raw) return { ...initial, ...JSON.parse(raw) };
  } catch {}
  return { ...initial };
}

let state: AppState = load();
const listeners = new Set<() => void>();

export function setState(update: Partial<AppState> | ((s: AppState) => Partial<AppState>)) {
  const patch = typeof update === "function" ? update(state) : update;
  state = { ...state, ...patch };
  try {
    localStorage.setItem(STATE_KEY, JSON.stringify(state));
  } catch {}
  listeners.forEach((l) => l());
}

/** Tell every screen to re-read things that live outside the saved state (for example lesson content). Nothing is saved. */
export function touch() {
  state = { ...state };
  listeners.forEach((l) => l());
}

export function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}
export const getState = () => state;
export function useAppState(): AppState {
  return useSyncExternalStore(subscribe, getState, getState);
}

/* ---------- small helpers ---------- */
export const newId = () => Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4);

/** Local calendar day as YYYY-MM-DD. */
export function dayKey(d: Date = new Date()): string {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}
export function addDays(d: Date, n: number): Date {
  const x = new Date(d);
  x.setDate(x.getDate() + n);
  return x;
}

/**
  STREAK RULES
  - A day counts when the learner finishes at least one lesson or game round.
  - The streak goes up by 1 the first time they do that on a new day.
  - If they miss a whole calendar day, the streak shows 0 and starts again.
*/
export function currentStreak(s: AppState): number {
  const today = dayKey();
  const yesterday = dayKey(addDays(new Date(), -1));
  return s.lastActiveDate === today || s.lastActiveDate === yesterday ? s.streak : 0;
}
export const activeToday = (s: AppState) => s.lastActiveDate === dayKey();
export const minutesTodayOf = (s: AppState) => (s.minutesDate === dayKey() ? s.minutesToday : 0);

export function greeting(d: Date = new Date()): string {
  const h = d.getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

export function displayName(u: User | null): string {
  if (!u) return "friend";
  return u.preferredName || u.name.split(" ")[0] || "friend";
}
