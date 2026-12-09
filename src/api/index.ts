/*
  THE APP'S DATA LAYER
  Every screen imports from here and nowhere else.
  store.ts     saved state (on this device), streak rules, small helpers
  remote.ts    the one fetch wrapper for the Python (FastAPI) backend
  content.ts   lessons, stories and videos: bundled copy first, then the server's copy
  sync.ts      sends progress to the server and copies the server's numbers back
  auth.ts      sign up, log in, one-time codes, social sign in, account settings
  progress.ts  lessons, streaks, games, stories, badges, notifications
  Without VITE_API_URL the app runs as a browser-only demo; with it, everything above talks to the server.
*/
export * from "./store";
export * from "./auth";
export * from "./progress";
export { remote } from "./remote";
export { loadContent } from "./content";
export { bootstrap } from "./sync";
