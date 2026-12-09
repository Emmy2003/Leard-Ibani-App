import { getContent } from "./content";
import { clearQueue, enqueue } from "./sync";
import { AppState, Notice, PROGRESS_RESET, Video, addDays, currentStreak, dayKey, getState, newId, setState } from "./store";

/* ---------- content types and getters ---------- */
export type Word = { id: string; ibani: string; english: string; audio: string; sample: boolean };
export type Lesson = { id: string; title: string; words: Word[] };
export type Unit = { id: string; title: string; lessons: Lesson[] };
export type Level = { id: string; order: number; title: string; units: Unit[]; comingSoon?: boolean };
export type LessonStatus = "done" | "current" | "locked" | "members";

/** Always read through here, so the screens see the server's content as soon as it arrives. */
const c = () => getContent() as any;
export const isSampleContent = () => Boolean(c().meta?.sample);
export const getIntroCards = () =>
  c().introCards as { id: string; scene: string; image?: string; kicker?: string; headline: string; text: string; cta?: string }[];
export const getGoals = () => c().goals as { id: string; label: string }[];
export const getLevelChoices = () => c().levelChoices as { id: string; label: string; hint: string }[];
export const getTimeOptions = () => c().timeOptions as { minutes: number; label: string; hint: string }[];
export const getBackgrounds = () => (c().backgrounds || []) as { src: string; scene: string; alt: string }[];
export const getSpecialChars = () => (c().specialChars || []) as string[];
export const getVideoCategories = () => (c().videoCategories || []) as string[];
export const getLevels = () => c().levels as Level[];

/* ---------- lessons and words ---------- */
export function isLevelLocked(level: Level): boolean {
  if (level.comingSoon) return true;
  return level.order > 1; // later levels open when the final test is passed (next stage)
}
// Worked out once per copy of the content, not once per lesson row on the home screen.
let openCache: { levels: Level[]; lessons: Lesson[] } | null = null;
const openLessons = (): Lesson[] => {
  const levels = getLevels();
  if (openCache?.levels !== levels)
    openCache = { levels, lessons: levels.filter((l) => !isLevelLocked(l)).flatMap((l) => l.units.flatMap((u) => u.lessons)) };
  return openCache.lessons;
};

/*
  GUEST MODE: browsing without an account. Guests can try the first unit of Level 1, the first story,
  Word Match and Listen & Pick, and the word of the day. Everything else needs a free account.
  (These limits are enforced in the app. When content moves to the server, enforce them there too.)
*/
export const GUEST_INCLUDES = [
  "The first unit of Level 1",
  "The first story",
  "Word Match and Listen & Pick games",
  "Word of the day",
  "Watching videos",
];
export const GUEST_EXCLUDES = [
  "The rest of the lessons and stories",
  "Fishing Boat Adventure",
  "Badges, levels and profile editing",
  "Saving progress across devices",
  "Adding videos",
];
export const isGuest = () => !!getState().user?.guest;
export function guestAllowsLesson(lessonId: string): boolean {
  const first = getLevels()[0]?.units[0];
  return !!first && first.lessons.some((l) => l.id === lessonId);
}
export const guestAllowsStory = (storyId: string) => getStories()[0]?.id === storyId;

export function getLessonStatus(lessonId: string): LessonStatus {
  if (isGuest() && !guestAllowsLesson(lessonId)) return "members";
  const flat = openLessons();
  const idx = flat.findIndex((l) => l.id === lessonId);
  if (idx < 0) return "locked";
  const done = getState().completedLessons;
  if (done.includes(lessonId)) return "done";
  const firstOpen = flat.findIndex((l) => !done.includes(l.id));
  return idx === firstOpen ? "current" : "locked";
}

export function findLesson(lessonId: string): { lesson: Lesson; unit: Unit; level: Level } | null {
  for (const level of getLevels())
    for (const unit of level.units) for (const lesson of unit.lessons) if (lesson.id === lessonId) return { lesson, unit, level };
  return null;
}

export function getNextLesson() {
  const done = getState().completedLessons;
  for (const level of getLevels()) {
    if (isLevelLocked(level)) continue;
    for (const unit of level.units)
      for (const lesson of unit.lessons) if (!done.includes(lesson.id)) return { lesson, unit, level };
  }
  return null;
}

/** Every word from the levels the learner can open. */
export const getUnlockedWords = (): Word[] => openLessons().flatMap((l) => l.words);
/** True while any word the learner can reach is still a placeholder. */
export const hasSampleWords = (): boolean => getUnlockedWords().some((w) => w.sample);

/** Random word of the day. The same word stays selected for the whole day; seen words are not repeated until the full library cycle has been used. */
export function getWordOfTheDay(): Word {
  const words = getUnlockedWords();
  if (!words.length) return { id: "none", ibani: "", english: "", audio: "", sample: false };
  const today = dayKey();
  const state = getState();
  if (state.wordOfDayDate === today) {
    const selected = words.find((word) => word.id === state.wordOfDayId);
    if (selected) return selected;
  }

  let seen = state.wordOfDaySeen || [];
  let available = words.filter((word) => !seen.includes(word.id));
  if (!available.length) {
    seen = [];
    available = words;
  }
  const randomIndex = crypto.getRandomValues(new Uint32Array(1))[0] % available.length;
  const selected = available[randomIndex];
  seen = [...seen, selected.id];
  setState({ wordOfDayDate: today, wordOfDayId: selected.id, wordOfDaySeen: seen });
  return selected;
}

/** Other words from the same unit, shown beside the word of the day. */
export function getRelatedWords(word: Word, n = 4): Word[] {
  for (const level of getLevels())
    for (const unit of level.units) {
      const all = unit.lessons.flatMap((l) => l.words);
      if (all.some((w) => w.id === word.id)) return all.filter((w) => w.id !== word.id).slice(0, n);
    }
  return [];
}

/*
  WORDS TO REVIEW
  Getting a word wrong adds 2 to its "owed" count; getting it right takes 1 off. Every game and lesson picks
  owed words first, so weak words keep coming back until they are right twice. Kept on the device.
*/
export function markWord(id: string, right: boolean) {
  const missed = { ...getState().missed };
  const owed = (missed[id] || 0) + (right ? -1 : 2);
  if (owed > 0) missed[id] = Math.min(owed, 6);
  else delete missed[id];
  setState({ missed });
}
export const getReviewCount = () => {
  const m = getState().missed;
  return getUnlockedWords().filter((w) => m[w.id]).length;
};
/** The learner's words, weakest first, the rest in random order. */
export function getPracticeWords(): Word[] {
  const m = getState().missed;
  const all = shuffle(getUnlockedWords());
  return all.sort((a, b) => (m[b.id] || 0) - (m[a.id] || 0));
}

export function shuffle<T>(arr: T[]): T[] {
  const a = [...arr];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

/* ---------- notifications ---------- */
export function addNotice(n: Omit<Notice, "id" | "at" | "read">) {
  setState((s) => ({ notices: [{ ...n, id: newId(), at: Date.now(), read: false }, ...s.notices].slice(0, 30) }));
}
export const markNoticeRead = (id: string) =>
  setState((s) => ({ notices: s.notices.map((n) => (n.id === id ? { ...n, read: true } : n)) }));
export const markAllNoticesRead = () => setState((s) => ({ notices: s.notices.map((n) => ({ ...n, read: true })) }));
export const clearNotices = () => setState({ notices: [] });

/** Runs when the app opens: streak reminders and the daily word notice, once per day. */
export function refreshReminders() {
  const s = getState();
  if (!s.user) return;
  if (s.user.remindDaily === false) return;
  const today = dayKey();
  if (s.lastReminder === today) return;
  const yesterday = dayKey(addDays(new Date(), -1));
  if (s.lastActiveDate === yesterday && s.streak > 0) {
    addNotice({
      kind: "streak",
      title: "Keep your streak alive",
      body: `Finish a lesson today to keep your ${s.streak} day streak.`,
    });
  } else if (s.lastActiveDate && s.lastActiveDate < yesterday && s.streak > 0) {
    addNotice({ kind: "streak", title: "Your streak ended", body: "Start a new one today with a short lesson." });
    setState({ streak: 0 });
  }
  addNotice({ kind: "info", title: "Your word of the day is ready", body: "Listen, then type what it means." });
  setState({ lastReminder: today });
}

/* ---------- activity, streak, rewards ---------- */
export function recordActivity(minutes: number) {
  const s = getState();
  const today = dayKey();
  const yesterday = dayKey(addDays(new Date(), -1));
  let { streak, lastActiveDate, longestStreak, activeDays } = s;
  let extended = false;
  if (lastActiveDate !== today) {
    streak = lastActiveDate === yesterday ? streak + 1 : 1;
    lastActiveDate = today;
    extended = true;
    activeDays = [...activeDays.filter((d) => d !== today), today].slice(-60);
  }
  longestStreak = Math.max(longestStreak, streak);
  const minutesToday = (s.minutesDate === today ? s.minutesToday : 0) + minutes;
  setState({ streak, lastActiveDate, longestStreak, activeDays, minutesToday, minutesDate: today });
  if (extended) {
    addNotice({
      kind: "streak",
      title: `${streak} day streak`,
      body: streak === 1 ? "You started a streak. Come back tomorrow to keep it going." : `You have learned ${streak} days in a row. Keep going.`,
    });
  }
  return { streak, extended };
}

export type LessonResult = {
  passed: boolean;
  pct: number;
  coins: number;
  bait: number;
  streak: number;
  extended: boolean;
  newWords: number;
};

export function completeLesson(lessonId: string, correct: number, total: number): LessonResult {
  const found = findLesson(lessonId);
  const s = getState();
  const pct = total ? correct / total : 0;
  if (!found || pct < 0.6) return { passed: false, pct, coins: 0, bait: 0, streak: currentStreak(s), extended: false, newWords: 0 };
  const first = !s.completedLessons.includes(lessonId);
  const coins = first ? 10 + Math.round(pct * 10) : 3;
  const bait = first ? 1 : 0;
  const fresh = found.lesson.words.map((w) => w.id).filter((id) => !s.wordsLearned.includes(id));
  setState({
    completedLessons: first ? [...s.completedLessons, lessonId] : s.completedLessons,
    wordsLearned: [...s.wordsLearned, ...fresh],
    coins: s.coins + coins,
    bait: s.bait + bait,
  });
  enqueue({ t: "lesson", lessonId, correct, total });
  const r = recordActivity(3);
  addNotice({
    kind: "lesson",
    title: "Lesson complete",
    body: `${found.unit.title}, ${found.lesson.title}: ${Math.round(pct * 100)}% correct.`,
  });
  return { passed: true, pct, coins, bait, streak: r.streak, extended: r.extended, newWords: fresh.length };
}

/* ---------- games ---------- */
export function spendBait(n = 1): boolean {
  const s = getState();
  if (s.bait < n) return false;
  setState({ bait: s.bait - n });
  enqueue({ t: "bait", amount: n });
  return true;
}

export function finishGame(game: string, score: number) {
  const s = getState();
  const coins = Math.floor(score / 25);
  const prev = s.gameBest[game] || 0;
  const newBest = score > prev;
  setState({ coins: s.coins + coins, gameBest: { ...s.gameBest, [game]: Math.max(prev, score) } });
  enqueue({ t: "game", game, score: Math.min(Math.max(0, Math.round(score)), 5000) });
  recordActivity(2);
  return { coins, newBest };
}

/* ---------- progress reset ---------- */
export function resetProgress() {
  setState({ ...(PROGRESS_RESET as Partial<AppState>), notices: [] });
  clearQueue();
  enqueue({ t: "reset" });
}

/* ---------- videos (YouTube) ---------- */
const YT_ID = /^[A-Za-z0-9_-]{11}$/;
/** Only a plain 11 character YouTube ID is ever allowed into a URL. Anything else becomes "". */
export const safeYoutubeId = (id: unknown): string => (typeof id === "string" && YT_ID.test(id) ? id : "");

export function youtubeIdFrom(input: string): string {
  return safeYoutubeId(parseYoutube(input));
}

function parseYoutube(input: string): string {
  const t = input.trim();
  if (/^[\w-]{11}$/.test(t)) return t;
  try {
    const u = new URL(t.startsWith("http") ? t : "https://" + t);
    const host = u.hostname.replace(/^www\./, "");
    if (host === "youtu.be") return u.pathname.slice(1, 12);
    if (host.endsWith("youtube.com") || host.endsWith("youtube-nocookie.com")) {
      const v = u.searchParams.get("v");
      if (v) return v.slice(0, 11);
      const m = u.pathname.match(/\/(?:embed|shorts|live|v)\/([\w-]{11})/);
      if (m) return m[1];
    }
  } catch {}
  return "";
}

export const getVideos = (): Video[] => ((c().videos || []) as Video[]);
export const getVideo = (id: string) => getVideos().find((v) => v.id === id) || null;

export function addVideo(input: { title: string; url: string; category: string }): Video {
  const youtubeId = youtubeIdFrom(input.url);
  if (!youtubeId) throw new Error("That does not look like a YouTube link. Paste the full link from YouTube.");
  if (!input.title.trim()) throw new Error("Give the video a title.");
  const video: Video = {
    id: "c" + newId(),
    title: input.title.trim(),
    category: input.category,
    channel: "Learn Ibani",
    youtubeId,
    duration: "",
    views: "",
    published: "Just added",
    description: "Added from a YouTube link.",
    custom: true,
  };
  setState((s) => ({ customVideos: [video, ...s.customVideos] }));
  return video;
}
export const removeVideo = (id: string) => setState((s) => ({ customVideos: s.customVideos.filter((v) => v.id !== id) }));


/* ---------- stories ---------- */
export type Story = { id: string; title: string; scene: string; summary: string; minutes: number; sample?: boolean; pages: { text: string }[]; quiz: { q: string; options: string[]; answer: number }[]; sources?: { title: string; url: string }[] };
export const getStories = () => (c().stories || []) as Story[];
export const getStory = (id: string) => getStories().find((x) => x.id === id);

/** Finishing a story counts as activity for the streak. Pass mark is 50% of the quiz. */
export function completeStory(id: string, correct: number, total: number) {
  const pct = total ? correct / total : 1;
  const passed = pct >= 0.5;
  const s = getState();
  const first = passed && !s.storiesDone.includes(id);
  const coins = passed ? (first ? 15 : 3) : 0;
  setState({
    coins: s.coins + coins,
    storiesDone: first ? [...s.storiesDone, id] : s.storiesDone,
    storyBest: { ...s.storyBest, [id]: Math.max(s.storyBest[id] || 0, Math.round(pct * 100)) },
  });
  enqueue({ t: "story", storyId: id, correct, total });
  const { streak } = recordActivity(3);
  return { passed, pct, coins, streak, first };
}


/* ---------- levels and badges (worked out from your progress, nothing extra to save) ---------- */
export type Badge = { id: string; title: string; text: string; icon: "learn" | "flame" | "trophy" | "stories" | "games" | "bait"; earned: boolean };

export function computeProgress(s: AppState) {
  const xp = s.wordsLearned.length * 5 + s.completedLessons.length * 20 + s.storiesDone.length * 15 + s.longestStreak * 10;
  const level = Math.floor(Math.sqrt(xp / 50)) + 1;
  const floor = 50 * (level - 1) ** 2;
  const next = 50 * level ** 2;
  const best = (g: string) => s.gameBest[g] || 0;
  const badges: Badge[] = [
    { id: "first-lesson", title: "First steps", text: "Finish your first lesson", icon: "learn", earned: s.completedLessons.length >= 1 },
    { id: "words-10", title: "Word collector", text: "Learn 10 words", icon: "learn", earned: s.wordsLearned.length >= 10 },
    { id: "streak-3", title: "On a roll", text: "Reach a 3 day streak", icon: "flame", earned: s.longestStreak >= 3 },
    { id: "streak-7", title: "One week strong", text: "Reach a 7 day streak", icon: "flame", earned: s.longestStreak >= 7 },
    { id: "story-1", title: "Story reader", text: "Finish a story", icon: "stories", earned: s.storiesDone.length >= 1 },
    { id: "story-all", title: "Keeper of history", text: "Finish every story", icon: "stories", earned: getStories().length > 0 && s.storiesDone.length >= getStories().length },
    { id: "angler", title: "Master angler", text: "Score 100 in Fishing Boat Adventure", icon: "bait", earned: best("fishing") >= 100 },
    { id: "player", title: "Game on", text: "Finish a round of any game", icon: "games", earned: best("fishing") + best("match") + best("listen") + best("spell") + best("history") > 0 },
  ];
  return { xp, level, floor, next, pct: Math.min(1, (xp - floor) / (next - floor)), badges };
}

/** Called whenever progress changes: tells the learner about badges they have just earned. */
export function checkBadges() {
  const s = getState();
  if (!s.user || s.user.guest) return;
  const fresh = computeProgress(s).badges.filter((b) => b.earned && !s.badgesSeen.includes(b.id));
  if (!fresh.length) return;
  setState({ badgesSeen: [...s.badgesSeen, ...fresh.map((b) => b.id)] });
  fresh.forEach((b) => addNotice({ kind: "badge", title: `Badge earned: ${b.title}`, body: b.text }));
}
