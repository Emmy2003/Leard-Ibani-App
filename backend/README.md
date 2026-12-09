# Learn Ibani backend (FastAPI)

Accounts, log in, lockout, email one-time codes, forgot password.

## Run
```
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then edit it (set SECRET_KEY)
set -a; source .env; set +a
uvicorn app.main:app --reload --port 8000
```
Then in the app folder create `.env.local` with `VITE_API_URL=http://localhost:8000` and run `npm run dev`. The dev command starts both Vite and the API (using `backend/.env`) when the API is not already running.
Without `SMTP_HOST` the code is printed in the server console (development only, never sent to the browser).

## PostgreSQL
Set `DATABASE_URL=postgresql://learn_ibani:change-me-locally@localhost:5432/learn_ibani` in `.env` (SQLite is used when it is `sqlite:///...`).
For a local database: `docker compose up -d` (uses `docker-compose.yml`). Tables are created automatically on first start.
Free hosted options: Supabase, Neon, Railway. Use their connection string and add `?sslmode=require`.
Note: the PostgreSQL path was written but could not be run in my sandbox (no server). The SQL is checked by a test and the same code passes on SQLite, but please run `python3 tests/test_service.py` and a sign up against a real Postgres once.

## Test
`python3 tests/test_service.py` (17 tests: lockout, OTP, reset, validation, injection, tokens).

## Rules enforced here
- 4 wrong passwords: locked 1 hour (2 hours on repeat). Correct password during a lock is refused.
- Wrong tries are slowed down; 20 wrong logins per IP per 15 minutes; 10 sign ups per IP per hour.
- Unknown emails get the same answer and the same timing as real ones.
- Passwords stored with scrypt (salted). Codes stored as HMAC hashes. Codes: 6 digits, 5 minutes, 5 tries, 30s resend wait, 5 per hour.
- Password reset signs out every old session. Tokens are signed and expire after 12 hours.
- SQL is always parameterised. Unknown request fields are rejected.

## Known limits (do before launch)
- SMS and WhatsApp return 501 until a provider is connected (Termii / Africa's Talking / Twilio / WhatsApp Business).
- Use PostgreSQL for real traffic (supported, see above). Add Alembic migrations before changing tables in production.
- Run behind HTTPS. Set TRUST_PROXY=true only behind your own proxy, or IP limits can be spoofed.
- Add a CAPTCHA after repeated failures, and an alert email when an account is locked.
- main.py was written but not run here (FastAPI could not be installed in my sandbox); service.py is fully tested. Please run `uvicorn` once and open /docs to confirm.
