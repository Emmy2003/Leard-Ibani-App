# Learn Ibani: Data Protection and Information Security Pack

Owner: Apex (the company building Learn Ibani). Version 1.0, 28 November 2026. Review every 12 months and after any incident or big change.

**Read this first.** These are working drafts written by the product team. They follow the Nigeria Data Protection Act 2023 (NDPA) and the NDPC's General Application and Implementation Directive 2025 (GAID). They are not legal advice. Before launch, a Nigerian data protection lawyer or a licensed DPCO (Data Protection Compliance Organisation) must review them. Anything in [square brackets] must be filled in by Apex.

## What is in the pack
| # | Document | Used for |
|---|----------|----------|
| 01 | `01-data-protection-policy.md` | The rules Apex follows for personal data (NDPA principles, roles, rights) |
| 02 | `02-privacy-notice.md` | The public notice users read (matches the in-app Privacy page) |
| 03 | `03-information-security-policy.md` | How we protect the app, servers and accounts |
| 04 | `04-incident-and-breach-response.md` | What to do in the first 72 hours of a breach, with the NDPC notice template |
| 05 | `05-data-subject-requests.md` | How to answer access, correction, deletion and other requests |
| 06 | `06-retention-and-deletion.md` | How long each kind of data is kept |
| 07 | `07-record-of-processing-ropa.md` | Record of Processing Activities and data inventory |
| 08 | `08-dpia.md` | Data Protection Impact Assessment for the app |
| 09 | `09-vendors-and-transfers.md` | Processors, social sign in providers, and cross-border transfers |
| 10 | `10-compliance-checklist.md` | Registration, DPO, audits, and what is still open |

## Where the app already matches these documents
Hashed passwords (scrypt), hashed one-time codes, lockout after 4 wrong passwords, rate limits per account and per network, 12 hour sessions that end on password change, injection protection, no secrets in the browser, guest data kept on the device only, and the user's own delete account button, Download my data button, report a mistake form and the age / parent consent tick box.

## Honest gaps (also in document 10)
- No DPO named, no NDPC registration decision, no lawyer review yet.
- Age check is a tick box only ("18 or older, or my parent or guardian agrees"). It records consent but cannot verify it. Management must decide if that is enough for under-18 learners (see 08).
- No automatic purge job for old codes (a scheduled clean-up is described in 06; the app removes expired rows when it checks limits).
- No central log monitoring, no penetration test, no backup restore test yet.
- Real hosting, email sender and database are not chosen, so documents 07 and 09 have blanks.
