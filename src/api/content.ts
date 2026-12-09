/*
  LESSON CONTENT (levels, words, stories, videos and the small lists the screens use)

  Order of trust, fastest first:
    1. src/data/content.json, bundled with the app, so the first screen never waits.
    2. The last copy the server sent, kept in localStorage, so the app also opens offline.
    3. The server (GET /api/content), fetched in the background; the screens refresh when it arrives.
  Guests get a trimmed copy from the server (first unit and first story only); signed-in learners get everything.
*/
import bundled from "../data/content.json";
import { call, getToken, remote } from "./remote";
import { touch } from "./store";

export type Content = Record<string, any>;

const CACHE_KEY = "learn-ibani:content:v1";
const valid = (c: any): c is Content => {
  if (!c || !Array.isArray(c.levels) || c.levels.length === 0) return false;
  return !c.levels.some((level: any) =>
    level.units?.some((unit: any) =>
      unit.lessons?.some((lesson: any) =>
        lesson.words?.some((word: any) =>
          /^Ibani word \d+$/i.test(word.ibani) || /^Meaning \d+$/i.test(word.english)
        )
      )
    )
  );
};

function restore(): Content | null {
  if (!remote) return null;
  try {
    const saved = JSON.parse(localStorage.getItem(CACHE_KEY) || "null");
    return valid(saved) ? { ...bundled, ...saved } : null;
  } catch {
    return null;
  }
}

let current: Content = restore() ?? (bundled as Content);
export const getContent = (): Content => current;

let ticket = 0;
/** Fetches the newest content. Safe to call often: only the latest answer is used, and failures keep what is on screen. */
export async function loadContent(): Promise<void> {
  if (!remote) return;
  const mine = ++ticket;
  try {
    const fresh = await call<Content>("/api/content", { auth: !!getToken() });
    if (mine !== ticket || !valid(fresh)) return;
    current = { ...bundled, ...fresh };
    try {
      localStorage.setItem(CACHE_KEY, JSON.stringify(fresh));
    } catch {}
    touch(); // re-render every screen that reads content
  } catch {
    // offline or the server is down: keep showing what we have
  }
}

/** After log out, forget the signed-in copy so a guest never sees it. */
export function forgetContent() {
  try {
    localStorage.removeItem(CACHE_KEY);
  } catch {}
  ticket++;
  current = bundled as Content;
  touch();
  void loadContent();
}
