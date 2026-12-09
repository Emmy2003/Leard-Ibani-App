/*
  PROGRESS SYNC
  The app updates coins, streak and completed lessons on the device straight away, so it feels instant and works
  offline. Each change is also put in a small saved queue and sent to the server in order. When the queue is empty
  the server's numbers are copied back, because the server is the one source of truth for a signed-in account.

  Guests, and the browser-only demo (no VITE_API_URL), never talk to the server for progress.
*/
import { RemoteError, call, getToken, remote } from "./remote";
import { forgetContent, loadContent } from "./content";
import { AppState, PROGRESS_RESET, getState, setState } from "./store";

export type Op =
  | { t: "lesson"; lessonId: string; correct: number; total: number }
  | { t: "story"; storyId: string; correct: number; total: number }
  | { t: "game"; game: string; score: number }
  | { t: "bait"; amount: number }
  | { t: "reset" };

type ServerProgress = Pick<
  AppState,
  | "streak" | "longestStreak" | "lastActiveDate" | "activeDays" | "coins" | "bait" | "minutesToday" | "minutesDate"
  | "completedLessons" | "wordsLearned" | "gameBest" | "storiesDone" | "storyBest"
> & { needsImport: boolean };

const QUEUE_KEY = "learn-ibani:queue:v1";
type Queue = { owner: string; ops: Op[] };

const owner = () => getState().user?.email || "";
export const canSync = () => {
  const u = getState().user;
  // The server only accepts progress from verified accounts, so wait until the email code is entered.
  return remote && !!getToken() && !!u && !u.guest && u.verified;
};

function readQueue(): Queue {
  try {
    const q = JSON.parse(localStorage.getItem(QUEUE_KEY) || "null");
    if (q && typeof q.owner === "string" && Array.isArray(q.ops)) return q;
  } catch {}
  return { owner: "", ops: [] };
}
function writeQueue(q: Queue) {
  try {
    q.ops.length ? localStorage.setItem(QUEUE_KEY, JSON.stringify(q)) : localStorage.removeItem(QUEUE_KEY);
  } catch {}
}
/** Only this account's waiting changes; another account's are kept untouched until that person signs in again. */
const myOps = (): Op[] => {
  const q = readQueue();
  return q.owner === owner() ? q.ops : [];
};

/** Drop every waiting change of this account (used by "reset my progress"). */
export function clearQueue() {
  localVersion++;
  writeQueue({ owner: owner(), ops: [] });
}

let localVersion = 0; // goes up on every local change, so an older server answer cannot overwrite a newer local one

/** Remember a change and start sending it. */
export function enqueue(op: Op) {
  if (!canSync()) return;
  localVersion++;
  const q = readQueue();
  const ops = q.owner === owner() ? q.ops : [];
  writeQueue({ owner: owner(), ops: [...ops, op].slice(-200) });
  void flush();
}

function send(op: Op): Promise<unknown> {
  switch (op.t) {
    case "lesson":
      return call("/api/progress/lesson", { auth: true, body: { lessonId: op.lessonId, correct: op.correct, total: op.total } });
    case "story":
      return call("/api/progress/story", { auth: true, body: { storyId: op.storyId, correct: op.correct, total: op.total } });
    case "game":
      return call("/api/progress/game", { auth: true, body: { game: op.game, score: op.score } });
    case "bait":
      return call("/api/progress/bait", { auth: true, body: { amount: op.amount } });
    case "reset":
      return call("/api/progress/reset", { auth: true, body: {} });
  }
}

/** A refusal the server will repeat however often we retry. */
const final = (e: unknown) =>
  e instanceof RemoteError && e.status >= 400 && e.status < 500 && ![401, 408, 429].includes(e.status);

let flushing: Promise<void> | null = null;
/** Sends waiting changes one at a time, in order. Stops at the first network or server problem and tries again later. */
export function flush(): Promise<void> {
  if (!flushing) {
    flushing = run().finally(() => {
      flushing = null;
    });
  }
  return flushing;
}

async function run() {
  let refused = false;
  while (canSync()) {
    const ops = myOps();
    if (!ops.length) break;
    try {
      await send(ops[0]);
    } catch (e) {
      if (!final(e)) return; // offline, 5xx, rate limited or signed out: keep the queue
      refused = true; // the server disagrees with this change: drop it and take the server's numbers
    }
    writeQueue({ owner: owner(), ops: myOps().slice(1) });
  }
  if (canSync()) await pull(refused);
}

/** Copy the server's progress into the app. */
export async function pull(force = false): Promise<void> {
  if (!canSync()) return;
  if (myOps().length) return void (await flush());
  const started = localVersion;
  try {
    let p = await call<ServerProgress>("/api/progress", { auth: true });
    if (p.needsImport) {
      // First sign in for this account: move over what was earned as a guest on this device.
      const s = getState();
      p = await call<ServerProgress>("/api/progress/import", {
        auth: true,
        body: {
          completedLessons: s.completedLessons,
          storiesDone: s.storiesDone,
          gameBest: s.gameBest,
          coins: s.coins,
          bait: s.bait,
          streak: s.streak,
          longestStreak: s.longestStreak,
          lastActiveDate: s.lastActiveDate,
        },
      });
    }
    if (!force && started !== localVersion) return; // something changed while we were waiting
    const { needsImport: _skip, ...fields } = p;
    setState(fields);
  } catch (e) {
    // offline: keep the numbers on the device
  }
}

/** Work to do right after a person signs in or the app starts with a saved login. */
export function onSessionStart() {
  void loadContent();
  void pull(true);
}

/** Log out: wipe the copy of the account's progress held on this device (the server keeps it) and show guest content. */
export function onSessionEnd(wasGuest: boolean) {
  if (!wasGuest) setState({ ...(PROGRESS_RESET as Partial<AppState>), notices: [] });
  forgetContent();
}

let wired = false;
/** Once, when the app opens. */
export function bootstrap() {
  void loadContent();
  void pull(true);
  if (wired || typeof window === "undefined") return;
  wired = true;
  // Back online: send what was waiting and refresh.
  window.addEventListener("online", () => {
    void loadContent();
    void flush();
  });
}
