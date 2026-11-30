# Learn Ibani

Learn the Ibani language and the story of the Bonny and Opobo people.
React + Vite web app. A Python (FastAPI) backend replaces the mock API later.

## Run it

```bash
npm install
npm run dev        # opens http://localhost:5173
npm run build      # production build in /dist
```

Needs Node 18 or newer. Open the dev address on your phone too (same Wi-Fi) to check the mobile view.

## What works now (stage 1)

- Splash, swipeable story intro, sign up, log in, continue as guest
- Choose your path: read history, learn the language, watch the video
- Setup: learning goal, level, daily goal, quick tour
- Home: continue card, learning path (levels, units, lessons), daily goal ring, streak, word of the day
- Settings: light, dark or system theme, daily goal, reset progress, log out
- Phone layout with bottom tabs, desktop layout (1024px and wider) with a left sidebar

Stories, Videos, Games, Profile and Lesson show a "Next build stage" card. They are built next.

## Where to change things

| To change | Edit |
| --- | --- |
| Colours, dark and light | `src/styles/theme.css` (one place) |
| Words, story cards, levels, lessons | `src/data/content.json` |
| Logo | replace `<Egret/>` in `src/components/Logo.tsx` with your `<img src="/logo.svg" />` and put the file in `/public` |
| Story illustrations | `src/components/Scene.tsx`, or swap for `<img>` tags |
| Word audio | drop `word-id.mp3` files into `/public/audio` (paths are already in `content.json`) |
| Data and login logic | `src/api/index.ts` (the mock API) |

## Content rule

All Ibani words and history in `content.json` are placeholders, marked "Sample content" in the app.
Replace them only with material checked by native speakers and historians.
The dictionary files from the 2005 Dictionary of Ibani and the 2024 New Testament are not to be used until permission is granted.

## Mock API and the Python backend

Every screen calls functions in `src/api/index.ts` and nothing else. Progress is stored in the browser (localStorage) and demo login stores no passwords.
To switch to FastAPI, keep the same function names and return shapes and replace their bodies with `fetch()` calls.

## Folder structure

```
src/
  api/          mock API (swap for the real backend later)
  components/   Layout (tabs and sidebar), Logo, Scene, Icon, Ring
  data/         content.json (all placeholder content)
  lib/          audio helper
  pages/        one file per screen
  styles/       theme.css (colours) and app.css (layout)
  theme/        light, dark and system theme provider
```

## Real backend (accounts, lockout, email codes)

A FastAPI backend is in `backend/` (see `backend/README.md`). The app uses it when `VITE_API_URL` is set (for example `VITE_API_URL=http://localhost:8000` in `.env.local`); without it the browser demo runs as before. With the backend: real emailed codes (the code is never sent to the browser), server-side lockout, hashed passwords, forgot password, signed sessions. SMS and WhatsApp wait for a provider. Profile photos and learning progress still stay on the device for now.

## Using the Ibani Library

The `ibani-library/` folder is the single source of truth for Ibani content. The app reads it through one command:

```
npm run content
```

- Only rows with `status = verified` and a named `verified_by` are used. Drafts never reach learners.
- Phrases become units by `category`; lexicon words become units by `pos`; every 3 words make a lesson.
- Audio is used only when its audio row is verified and its consent record exists and is not withdrawn. Clips are copied to `public/audio`.
- While the library has no verified rows, the command changes nothing and the app keeps its sample content.
- Do not put the 2024 New Testament or the 2005 dictionary into the library until `sources.csv` shows permission granted.

## Build checklist

- [x] Foundation: project, theme, dark and light modes, desktop shell, theme-aware logo
- [x] Welcome, sign up and log in over a rotating background slideshow (photos go in public/backgrounds, set in content.json)
- [x] Validated sign up (8+ chars, upper, lower, number, special, confirm) and log in; 4 wrong passwords locks the account for 1 hour (2 hours if repeated)
- [x] OTP screen: choose Email, SMS or WhatsApp, 6 digit code, expiry, resend timer, 5 tries (demo shows the code on screen)
- [x] "What should we call you?" and greetings: Welcome, Name / Good morning, Name
- [x] Setup: goal, level, daily time with options and nothing preselected
- [x] Log out visible on every screen; notification bell and panel
- [x] Streak: week view, plain explanation, reminders
- [x] Word of the day (home card and practice page)
- [x] Lessons: hear a word, type the meaning, then follow-ups (meaning to Ibani, listen and pick), results, coins and bait
- [x] Games: Fishing Boat Adventure, Word Match, Listen and Pick
- [x] Editable profile: photo or colour, names, phone, country, about, goal, level, daily time
- [x] Videos like YouTube: search, categories, watch page on our site, add by YouTube link
- [x] Stories (reading view and quiz, 3 sample stories marked as sample)
- [ ] Level final test and placement test
- [x] Levels and 8 badges (leaderboard not built)
- [x] Continue as guest with limits (first unit, first story, 2 games), keeps progress on sign up
- [x] Continue with Google, Facebook, LinkedIn (needs backend and each provider's keys)
- [x] Terms, Privacy (drafts), 404, error screen, expired session
- [x] Settings: change password, delete account, notification choices, report a mistake
- [x] Splash: Powered by Apex, copyright, Facebook / X / Instagram / YouTube links (edit src/config/brand.ts), motion on every screen, first-login app tour, welcome message
- [x] Policy pack in docs/policies (NDPA 2023): data protection, privacy, security, breach, requests, retention, ROPA, DPIA, vendors, checklist
- [x] Age / parent consent tick box, Download my data
- [x] Self attack test (21 tests) and report with 9 fixes: docs/security/ATTACK-TEST-REPORT.md. An independent penetration test is still needed before launch
- [x] Deploy kit: Dockerfile, nginx config, CI, deploy/DEPLOY.md
- [x] Forgot password (email code, new password, clears the lock)
- [ ] Remaining Figma screens: premium, AI tutor chat (demo), tone settings, offline downloads, family challenge, dictionary
- [ ] Offline support (service worker)
- [x] Backend v1: accounts, lockout, email OTP, forgot password, profile (backend/)
- [x] PostgreSQL supported (DATABASE_URL), needs a first run on a real server
- [ ] Backend v2: SMS/WhatsApp OTP, progress and videos stored on the server, CAPTCHA
- [x] Ibani Library connected (npm run content)
- [ ] Real content: Ibani words, audio recordings, history text, photos and YouTube IDs from native speakers

## Security notes (read before launch)

Done in the demo (browser): 4-attempt lockout (1h, then 2h), slowing down repeated wrong tries, same error for unknown emails, same response time for unknown emails, one login attempt processed at a time, OTP expiry + 5 tries + 30s resend + 5 codes per hour, forgot-password with the same rules, salted password hashes.

MUST be rebuilt in the Python backend (browser storage can be cleared or edited by an attacker): lockouts and counters stored on the server, rate limits per IP and per account, bcrypt/argon2 password hashing, real OTP sending (never return the code to the browser), HTTPS only, secure session cookies or short-lived tokens, CAPTCHA after repeated failures, alert email on lock or password change, logging, and a breached-password check.

### Injection protection

Done in the app: React escapes all text (no innerHTML, eval or dangerouslySetInnerHTML anywhere); names, email, phone and country use allow-lists; YouTube links are reduced to a plain 11 character ID before use; uploaded photos are re-drawn on a canvas and only `data:image` pictures are shown; tampered saved data cannot inject a video URL or photo link.

Backend MUST: use parameterised queries or an ORM (never build SQL from text), validate every input again on the server with Pydantic, return JSON only, limit upload size and type, and send these headers in production:
`Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data: https://i.ytimg.com; frame-src https://www.youtube-nocookie.com; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'`, plus `X-Content-Type-Options: nosniff` and `Referrer-Policy: strict-origin-when-cross-origin`. (The inline theme script in index.html needs a hash or nonce added to script-src.)
Library CSVs: a cell starting with = + - or @ can run as a formula in Excel. Open files as text, or prefix such cells with an apostrophe.
