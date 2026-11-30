# 08. Data Protection Impact Assessment (DPIA): Learn Ibani

Date: 28 Nov 2026 (draft). Assessor: [name]. Reviewed by DPO: [name]. Redo before launch, and before any change marked "needs a new DPIA".

## 1. Why a DPIA
The app is open to the public, includes young learners, and relates to a specific community. Child data and large-scale processing are the kinds of things the NDPA and GAID say need an assessment before processing begins.

## 2. What we process
See 07. In short: names, emails, optional phone and country, learning progress. No payment data, no location, no photos or recordings of users, no ethnicity field.

## 3. Necessity and fairness
- Each field is needed to run the feature, or is optional.
- Guests give us nothing.
- Social sign in is optional.
- No advertising, no selling data, no profiling.

## 4. Risks and what reduces them
| Risk | Likelihood | Harm | Controls | Left over |
|---|---|---|---|---|
| Stolen accounts by password guessing | Medium | Medium | Lockout, rate limits, strong password rules, codes | Low |
| Database leak (names, emails, hashes) | Low | High | Hashing, no public database, encryption, least access, breach plan (04) | Medium until pen test is done |
| Leak of sign in codes | Low | Medium | Hashed, 5 minutes, 5 tries, never sent to browser | Low |
| Children's data used without parent consent | **Medium** | High | Age confirmation at sign up, parent consent text, minimum data, no chat or public profiles | **Medium: tick box only, not verified** |
| Account takeover through social sign in | Low | Medium | Signed state, no auto-link on unverified email, one-time exchange | Low |
| Data sent to foreign servers without protection | Medium | Medium | Choose hosts with agreements; document transfers (09); prefer a Nigerian or African region if available | Medium until host chosen |
| Wrong or harmful content about a community | Medium | Medium (not a privacy harm but a trust one) | Real content only from speakers; Report a mistake; permissions for sources | Low |
| User cannot exercise rights | Low | Medium | Settings tools, 05 procedure | Low |
| Over-keeping data | Medium | Low | 06 schedule and clean-up jobs | Low once jobs run |

## 5. Legitimate interest test (security logging)
Purpose: stop account guessing. Needed: yes, no other way to block guessing. Balance: we keep only email, network address and time, delete after 24 hours, and use it for nothing else. The user's interest in not being logged is outweighed by the interest in not having their account broken into.

## 6. Children: decision needed (management)
Options: (A) 18+ only; (B) allow under-18 with parent or guardian consent at sign up; (C) a separate school or family mode later.
**Recommended:** B, with a clear tick box ("I am 18 or older, or my parent or guardian agrees") plus parent contact for under-18, minimum data, and a new DPIA before adding any social feature. Because the audience includes schools in Bonny and Opobo, expect many minors.

## 7. Actions before launch
1. Decide if the age and parent tick box (built) is enough, or add parent email verification. Owner: Management.
2. Choose host, database region and email sender; fill 09. Owner: Engineering.
3. Name the DPO and decide NDPC registration (10). Owner: Management.
4. Independent security test. Owner: Engineering.
5. Lawyer or DPCO review of 01, 02 and this DPIA. Owner: Management.

## 8. Sign-off
DPO: [name, date]. Management: [name, date].
