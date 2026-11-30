# Attack test report: Learn Ibani backend

Date: 29 Nov 2026. Tester: the build team (self-test, **not** an independent penetration test).
Method: `backend/tests/test_attacks.py` (21 attack tests) plus code review of every route. A test passes when the attack **fails**. Run it any time with `python backend/tests/test_attacks.py`; CI runs it on every change.

## Found and fixed
| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | Medium | A person who had **not verified their email** received a working session and could use every API route | The API now refuses unverified sessions, except to show their own profile, save profile fields and log out |
| 2 | Medium | **Log out did not end the session on the server.** A copied token kept working for up to 12 hours | New `POST /api/auth/logout` raises the session version; the app calls it. Password change, reset and delete already did this |
| 3 | Medium | **Forged forwarded-address header.** The API trusted the first address in `X-Forwarded-For`, which the visitor controls, so per-network limits could be dodged by sending a fake address on each try | The API now counts back from the end by the number of trusted proxies (`PROXY_HOPS`, default 1) |
| 4 | Low to Medium | Emails containing a **NUL byte** (`a@x.com\x00.evil.com`) or **look-alike letters** (full-width "ａ") were accepted | Control, zero-width and direction-override characters are refused, and the email must equal its normalised form |
| 5 | Low | Validation errors **repeated what was submitted**, including passwords | Custom handler returns only the names of the wrong fields |
| 6 | Low | **No request size cap** | 16 KB cap (`MAX_BODY`); requests with no declared size are refused |
| 7 | Low | Old sign in codes, social login codes and lock records were never removed, so tables could grow without limit | `purge()` runs hourly as a safety net and can be scheduled daily |
| 8 | Low | A signed token with a non-numeric subject would cause a server error | Handled as an invalid token |
| 9 | Low | The Docker image started in development mode (API docs open) unless the host set `APP_ENV` | Image defaults to `APP_ENV=production` and `TRUST_PROXY=true` |

## Attacks that failed (the defence held)
Forged tokens (algorithm "none", wrong key, wrong algorithm, expired, wrong version, no expiry, body swapped under an old signature, 100 KB garbage); using a token after delete or logout; changing fields you must not (verified, password, id, email, admin flags); bad profile values (huge numbers, path tricks, scripts, header injection, direction override); SQL and script text in names and emails; case and space variants of an email dodging a lock or creating duplicates; 40 parallel password guesses (never more than the 4 allowed got through); one address guessing 20+ accounts; telling real accounts from fake ones by response or reset-code mail; replaying a used code; using a reset code to verify; guessing codes past 5 tries; odd code formats; expired codes; email bombing past 5 per hour; guessing the password through change-password or delete-account with a stolen session; forged social sign in state; replaying, expiring or guessing the one-time social login code; a social account with an unverified email taking over an existing account.

## Known limits we accepted (decide with management)
- **Lockout can be abused.** Anyone who knows an email can lock that account for 1 hour by guessing wrong 4 times. The owner can unlock it by resetting the password with an email code. Alternative later: lock by (email + device) or add a CAPTCHA.
- **Sign up reveals whether an email has an account** (it says "already exists"). Needed for good usability; limited to 10 sign ups per network per hour.
- **Wrong-password counter has no time decay**, so 3 wrong tries a month apart count together.
- **Email pre-hijack.** A stranger can register someone else's email (unverified). If the real owner later types a code that the stranger triggered, the owner would verify the stranger's account. The owner is protected if they use Forgot password, which replaces the password and ends all sessions.
- Per-network limits can be shared by many people behind one school or office address.

## Not tested yet (needs a deployed system)
The FastAPI layer is exercised only by stand-in checks here (the real framework could not be installed in the build sandbox): the new proxy-header, size-limit and error-handler code was run against a stub of FastAPI, not the real one. Not yet done: PostgreSQL, real TLS and security headers, CORS in a browser, real OAuth flows, load and flood tests, dependency vulnerability scan (`pip-audit`, `npm audit`), secret scan, and an **independent penetration test** (recommended before public launch). After deployment run OWASP ZAP against the live address.
