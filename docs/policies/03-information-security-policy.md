# 03. Information Security Policy

Scope: the Learn Ibani app, API, database, source code, email and hosting accounts, laptops used to work on them.
"Status" says whether the control exists **now in the code** (Built), must be **set up when we deploy** (Deploy) or is **a process we must start** (Process).

## 1. Accounts and passwords
| Control | Status |
|---|---|
| Passwords: 8 to 128 characters, upper, lower, number, special | Built |
| Passwords stored with scrypt and a unique salt; never logged | Built |
| 4 wrong passwords lock the account for 1 hour (2 hours if repeated), with a growing delay between tries | Built |
| Same answer and timing for unknown emails (no account guessing) | Built |
| Per-network limits: 20 wrong logins per 15 minutes, 10 sign ups per hour, 20 codes per hour | Built |
| One-time codes: 6 digits, stored hashed, 5 minutes, 5 tries, 30 second resend, 5 per hour; never sent to the browser | Built |
| Password change or reset ends all other sessions; Log out ends the session on the server too | Built |
| Unverified accounts cannot use the API (only see their own profile and log out) | Built |
| Forged forwarded-address headers cannot dodge per-network limits; requests over 16 KB refused; validation errors never echo what was sent | Built |
| Attack tests (21) run on every change; report in docs/security/ATTACK-TEST-REPORT.md | Built |
| Wrong-password checks for change password and delete account are rate limited (5 per 15 minutes) | Built |
| Social sign in: signed state token, one-time 60 second exchange code, no auto-link on unverified email, no password from the provider | Built |
| Staff accounts (hosting, database, email, GitHub) use a password manager and two-step verification | Process |

## 2. Application security
| Control | Status |
|---|---|
| Server checks every input (length, format, allowed values); unknown fields refused | Built |
| Database queries use parameters only (no SQL built from user text) | Built |
| React escapes output; user text is never inserted as HTML; YouTube links accepted only as an 11 character ID | Built |
| Sessions are signed tokens that expire in 12 hours | Built |
| CORS limited to our own app address | Built, set `ALLOWED_ORIGINS` |
| Security headers and Content-Security-Policy | Deploy (deploy/nginx.conf) |
| API docs switched off in production (`ENV=production`) | Built |
| Error screen shows no technical detail to users | Built |

## 3. Data protection in the system
- HTTPS only, with HSTS (Deploy).
- Database not open to the internet; reachable only from the API (Deploy).
- Secrets (`SECRET_KEY`, database password, email password, provider secrets) live only in the host's secret settings, never in Git or the app (Process, `.env` is git-ignored).
- Rotate `SECRET_KEY` if it leaks (this signs everyone out).
- Database encrypted at rest and daily backups, kept [35] days, restore tested every quarter (Deploy and Process).
- Personal data is not copied to laptops, chat or email. Test data is made up.

## 4. Access control
- Least privilege: only named people have production access. The list is kept by the DPO and reviewed every 6 months.
- Access removed the same day someone leaves.
- Content volunteers use the content tools only.
- Every production change by pull request with a second person reading it where possible.

## 5. Development and change
- CI runs the backend tests and type check on every change (`.github/workflows/ci.yml`).
- Dependencies updated monthly; security fixes within 7 days of release (turn on Dependabot).
- No real user data in tests or screenshots.
- A short DPIA (08) is done before adding chat, voice recording, public profiles, payments or new sharing.

## 6. Logging and monitoring
- API logs show time, route and result code, never passwords, codes, tokens or full request bodies (Deploy: check host logging).
- Alerts for many 423 (locked), 429 (rate limited) or 5xx answers (Process).
- Logs kept 90 days.

## 7. Vendors
Only vendors in 09. Each must offer encryption, a data processing agreement and a way to delete our data.

## 8. Devices
Laptops: disk encryption, screen lock, updates on, no shared accounts.

## 9. Testing
- Before launch: an independent security test of the app and API (Process).
- Yearly after that, and after major changes.
- Fix order: critical within 48 hours, high within 7 days, medium within 30 days.

## 10. Incidents
Follow 04. Everyone reports, nobody hides.

## 11. Review
By the DPO and lead engineer every 12 months, and after any incident.
