# Launch runbook: Learn Ibani

Do these in order. Tick each box. Budget about 2 to 3 hours the first time. You need: a GitHub account, a Render account (API + database), a Netlify account (app), an email sender, and your own domain if you have one (optional for the demo).

## 0. Get the code online (10 min)
- [ ] Create a **private** GitHub repository and push this folder to it. Check that `.env` is NOT in it.
- [ ] Turn on Dependabot and secret scanning in the repo's Security settings.
- [ ] The CI workflow (`.github/workflows/ci.yml`) runs on the first push. All checks should be green.

## 1. Email sender (15 min)
Sign in codes need real email. Easiest options:
- **Brevo** (free daily allowance): create an account, verify a sender email or domain, then SMTP & API > SMTP keys. Host `smtp-relay.brevo.com`, port 587.
- **Gmail** (demo only): turn on 2-step verification, create an App Password, host `smtp.gmail.com`, port 587. Sends from your own address, so it looks less professional.
Write down: `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, and the `MAIL_FROM` address.

## 2. API and database on Render (20 min)
- [ ] Render > New > **Blueprint** > pick the repo. It reads `render.yaml` and creates the API and a PostgreSQL database in Frankfurt.
- [ ] Fill in the values it asks for. For now put placeholders for the two addresses; you fix them in step 4.
- [ ] Wait for the deploy. Open `https://YOUR-API.onrender.com/health`. It must say `{"ok": true}`.
- [ ] Record the host, region and plan in `docs/policies/09-vendors-and-transfers.md` and accept Render's data processing agreement.

## 3. The app on Netlify (15 min)
- [ ] Netlify > Add site > Import from Git > pick the repo. `netlify.toml` sets the build.
- [ ] Environment variable: `VITE_API_URL` = `https://YOUR-API.onrender.com`
- [ ] In `netlify.toml` replace `https://api.example.com` in `connect-src` with your API address. Commit and push.
- [ ] Open the app address on your phone. Deep links such as `/lesson/1` must open (no 404).

## 4. Connect the two (5 min)
On Render > the API > Environment, set:
- `ALLOWED_ORIGINS` = your app address (for example `https://learn-ibani.netlify.app`)
- `FRONTEND_URL` = the same address
- `PUBLIC_API_URL` = your API address
Save. The API restarts.

## 5. Check it from outside (5 min)
```
python3 scripts/smoke_test.py https://YOUR-API.onrender.com https://YOUR-APP.netlify.app
```
Every line must say PASS. Fix anything that says FAIL before going on. Then do a real sign up in the app: the code must arrive in the inbox within a minute.

## 6. Social sign in (optional, 20 min each)
Register this redirect address with each provider: `https://YOUR-API/api/auth/oauth/<google|facebook|linkedin>/callback`
- Google: Cloud Console > APIs & Services > Credentials > OAuth client (Web).
- Facebook: developers.facebook.com > Facebook Login. The app must be in Live mode.
- LinkedIn: developers.linkedin.com > "Sign In with LinkedIn using OpenID Connect".
Put each ID and secret into the Render environment. A provider without keys stays greyed out.

## 7. Scan it like an attacker (30 min)
- [ ] OWASP ZAP (free, zaproxy.org): run **Automated Scan** against the app address, then against the API address. Save the report to `docs/security/`.
- [ ] Fix anything rated High. Note Medium ones in `docs/security/ATTACK-TEST-REPORT.md`.
- [ ] Run `pip-audit -r backend/requirements.txt` and `npm audit`. CI also does this.
- [ ] Only scan your own sites.

## 8. Before you show anyone
- [ ] Log in, play, log out, log in again on a second phone. Delete a test account in Settings.
- [ ] Back up: Render database > Backups is on. Do one test restore into a scratch database.
- [ ] Policies: fill the [brackets] in `docs/policies`, name the Data Protection Officer, have a lawyer read them.
- [ ] Replace placeholder social links in `src/config/brand.ts`.
- [ ] Remove or clearly mark every "Sample content" item.
- [ ] Set a monthly reminder for dependency updates and a daily or weekly look at the logs for many 423 (locked) and 429 (rate limited) answers.

## If something goes wrong
- Codes not arriving: check the SMTP values and the Render logs (look for "SMTP"). In production the API refuses to start sending without SMTP.
- App says "Cannot reach the server": `ALLOWED_ORIGINS` does not match the app address exactly (no trailing slash), or `VITE_API_URL` is wrong. Rebuild after changing it.
- Everyone shares one lock or limit: `TRUST_PROXY` or `PROXY_HOPS` is wrong, so the API sees the proxy's address for every visitor.
- Suspected breach: follow `docs/policies/04-incident-and-breach-response.md`. The 72 hour clock matters.
