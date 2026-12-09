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

# Second pass: repeats, Library, games
- Removed repeats: Log out (was in the sidebar and the top bar on desktop), the streak (chip and Home card), the bait count
  (chip, Games text and fishing pill), the "Sample content" tag twice on Home, "Up next" next to the Continue card,
  and the Home subtitle that said what the streak card already says. "Browse the library" button is gone: Library is now a tab.
- Library: Ibani word + English meaning on every row, Listen button, search in both languages, words starting with
  your search first, "Show more" (it used to stop at 100), "From my lessons" filter, lesson words merged in so nothing appears twice.
- Fishing: type the meaning of the glowing fish to catch it (90 s, hints, "so close" retry, missed words listed).
- New game Spell It (hear it, write it in Ibani with tone-mark buttons). Match has a timer and speed bonus.
  Listen & Pick plays each word automatically and shows the word and meaning after you answer.

# Third pass: history and smarter games
- Four sourced stories replace the placeholders: His Majesty from birth to the throne; thirty years on the throne
  (coronation 21 December 1996, anniversary 21 December 2026); the Bonny Kingdom Boat Regatta; the Amanyanabo Football
  Tournament. Each ends with its sources. Details I could not verify (Queen Kambasa, past tournament winners, the
  anniversary programme) are deliberately left out until you supply them.
- An existing database keeps its old stories. To load the new ones: `cd backend && python -m app.seed --replace`
  (a brand new database seeds itself).
- Games remember the words you miss (kept on the device). Fishing, Match, Listen, Spell It and lessons all bring weak words
  back first; the Games page tells you how many need practice.
- New game: Bonny History Quiz (3 lives, 20 s clock, streak, speed bonus; questions come from the story quizzes and each
  mistake links back to its story).
