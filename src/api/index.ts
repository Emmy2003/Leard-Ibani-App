/*
  MOCK API LAYER
  Every screen imports from here and nowhere else.
  store.ts     state, streak rules, small helpers
  auth.ts      sign up, log in, lockout, one-time codes, validation
  progress.ts  content, lessons, streak, notifications, games, videos
  When the Python (FastAPI) backend is ready, replace the function bodies
  with fetch() calls and keep the names and return shapes.
*/
export * from "./store";
export * from "./auth";
export * from "./progress";
