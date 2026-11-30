# 07. Record of Processing Activities (ROPA) and Data Inventory

Kept by the DPO. Review every 6 months (GAID asks the DPO for semi-annual reports based on this record). Update when a feature or vendor changes.

**Controller:** [Apex legal name], [address]. **DPO:** [name, email]. **Last reviewed:** 28 Nov 2026 (draft).

## Processing activities
| # | Activity | Purpose | People | Data | Basis | Shared with | Outside Nigeria? | Kept |
|---|---|---|---|---|---|---|---|---|
| 1 | Accounts and sign in | Create and secure accounts | Learners (adults, and minors with parent consent) | Name, email, password hash, verified flag, join date | Contract | Hosting, database | [Depends on host region] | See 06 |
| 2 | Sign in codes | Verify email, reset password | Learners | Email, hashed code, times, tries | Contract, legitimate interest | Email sender | [Depends on provider] | Minutes |
| 3 | Lockout and rate limits | Stop password guessing | Anyone who tries to sign in | Email, network address, times | Legitimate interest | Hosting | [Depends on host] | 24 hours |
| 4 | Profile | Personalise | Learners | Preferred name, goal, level, daily time, path, country, phone, bio, picture colour, reminder choices | Contract; consent for optional fields | Hosting, database | [Depends] | See 06 |
| 5 | Learning progress | Show progress, streak, badges | Learners | Lessons, words, stories, games, coins, streak | Contract | Hosting, database | [Depends] | See 06 |
| 6 | Social sign in | Let people sign in with Google, Facebook, LinkedIn | Learners who choose it | Provider ID, name, email, verified flag | Consent | The provider | Yes (US) | While account open |
| 7 | Reports | Fix content mistakes | Learners | Page, message, account | Legitimate interest | Hosting | [Depends] | [24] months |
| 8 | Videos | Show learning videos | Learners | YouTube player may set its own cookies; we send no personal data | Legitimate interest | YouTube (Google) | Yes (US) | n/a |
| 9 | Reminder emails (optional) | Remind to practise | Learners who opt in | Email, streak state | Consent | Email sender | [Depends] | Until opt out |
| 10 | Guest mode | Try without an account | Anyone | Progress on their device only | n/a (stays on device) | none | no | on device |

## Special categories and children
- No sensitive data (health, religion, ethnicity, biometrics) is asked for. The app teaches about an ethnic community's language and history, but we do **not** record a user's ethnicity. Do not add such a field without a DPIA (08).
- Under-18 learners: see 08.

## Security measures
See 03. Technical summary: scrypt password hashes, HMAC-hashed codes, signed 12-hour sessions, limits and lockouts, encrypted connections, least access, backups.

## Systems
| System | Holds | Owner |
|---|---|---|
| Learn Ibani web app | Browser local storage (session token, guest progress, theme) | Engineering |
| Learn Ibani API | Accounts, codes, limits, reports, identities | Engineering |
| PostgreSQL database | Same | Engineering |
| Email sender | Recipient email, message | Engineering |
| Source code host | Code only (no personal data) | Engineering |
