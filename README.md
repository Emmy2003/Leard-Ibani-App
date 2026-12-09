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

## Build checklist

- [x] Foundation: project, theme, dark and light modes, desktop shell
- [x] Onboarding: splash, story intro, sign up, log in, guest, choose path, setup
- [x] Home and learning path
- [ ] Lessons: word cards, listening, typing practice, match, quiz, results, bait and coins
- [ ] Level final test and placement test
- [ ] Stories and videos
- [ ] Games: Fishing Boat Adventure, word matching
- [ ] Profile, achievements, leaderboard
- [ ] Remaining Figma screens: premium, AI tutor chat (demo), tone settings, offline downloads, family challenge, report a mistake, dictionary
- [ ] Offline support (service worker)
- [ ] FastAPI backend
