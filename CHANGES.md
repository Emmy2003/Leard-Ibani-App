# What changed in this pass

## Frontend linked to the backend
- `src/api/remote.ts` one client: timeouts, no needless CORS pre-flight, signs out cleanly when the login expires.
- `src/api/content.ts` lessons come from `GET /api/content` (bundled copy first, saved copy offline).
- `src/api/sync.ts` lessons, stories, games, bait and reset are sent to the server through a saved queue that survives
  offline use; the server's numbers are copied back. Guests and the demo mode never call the server.
- Set `VITE_API_URL` (see `.env.example`). Empty = browser-only demo.
- Social sign-in buttons only show for providers the server has keys for; none configured = block hidden.

## Backend
- One shared, locked database connection (was two unlocked ones shared across threads: random 500s under load).
- Wrong-password delay no longer runs while the database is locked.
- Fresh deploys seed themselves from `backend/app/seed_content.json` (the Docker image used to start empty).
- `/api/content` is cached in memory, gzip'd and ETag'd. New `POST /api/progress/reset`.
- Streak days follow `APP_TIMEZONE` (default Africa/Lagos) instead of UTC. Search no longer treats % and _ as wildcards.

## Bugs fixed
- Typo `fonts.googleaps.com` meant the font never loaded; the CSP also blocked fonts and the inline theme script.
- Lesson crashed on a lesson with no words; Listen game could crash (variable used before it was defined).
- Two words with the same English meaning (e.g. "please") could appear as right and wrong answers together.
- Typed answers had to match the whole line, e.g. "Good morning (lit. Have you broken the day?)"; any one meaning now counts.
- Fishing game re-rendered React 60 times a second; now only when a visible number changes.
- Slideshow requested `/` as an image when no photo was set. "Next story" broke on non-numbered ids.

## Speed
- Pages load on demand (main bundle ~18 KB of app code; the 2,500-word library is its own file, fetched only on /library).
- React in its own cacheable chunk; slideshow keeps 3 slides in the page instead of all; duplicate images removed from /public.
