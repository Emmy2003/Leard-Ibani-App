# 04. Incident and Breach Response Plan

**A personal data breach** is any loss, theft, leak, unauthorised access, change or destruction of personal data, accidental or on purpose. Examples: leaked database backup, stolen laptop with data, wrong person emailed, hacked admin account, leaked secret key, a bug that shows one user another's data.

**The clock starts when we become aware.** Under the NDPA (section 40) and GAID, the NDPC must be notified **within 72 hours** of becoming aware, and affected people **without delay** if the breach is likely to put them at high risk.

## Team
Incident lead: [name] (DPO). Technical lead: [name]. Management contact: [name]. Phone numbers are kept in [secure place]. Keep a second contact for each.

## Steps
**0 to 1 hour: Report and contain**
1. Anyone who suspects a breach tells the DPO immediately by [phone/WhatsApp group] (then writes it down). Do not delete evidence.
2. Technical lead contains it: disable the exposed account or key, rotate `SECRET_KEY` (signs everyone out), rotate database and email passwords, block the abusive address, take the page or route offline if needed.
3. Open the incident log (template below) and note the time we became aware.

**1 to 24 hours: Assess**
4. What data (names, emails, hashed passwords, phone numbers, progress)? How many people? Any children? Is the data readable by the attacker (hashed passwords are slower to abuse, plain text is not)?
5. Is there a likely risk to people (identity theft, spam or phishing, harassment, loss of access)? Record the decision and the reason.

**By 72 hours: Notify**
6. If personal data is at risk, the DPO sends the NDPC the notice (template below) through the Commission's official channel [confirm current channel at ndpc.gov.ng]. If some facts are missing, send what we know and add later; do not wait past 72 hours.
7. If the risk to people is high, tell them without delay, in plain language: what happened, what data, what we have done, what they should do (change password, watch for fake emails), and who to contact.
8. Where a processor (host, email provider) caused or found it, they must tell us without delay under our agreement; the 72 hours still runs from when **we** know.

**After: Recover and learn**
9. Fix the cause, restore from clean backups, check the fix, watch the logs for a week.
10. Write a short report within 14 days: timeline, cause, impact, what changes. Update 03, 07 and 08 if needed. Keep the log for at least 5 years.

## Notice to the NDPC (template)
- Organisation, RC number, contact and DPO: 
- Date and time the breach happened (or estimate) and when we became aware:
- What happened (nature of the breach):
- Kinds and approximate number of people and records affected (note if children):
- Likely consequences for them:
- What we have done and will do to reduce harm:
- Whether and when people were told:
- Any processors or other countries involved:

## Incident log (copy for each incident)
| Time | What was seen / done | By whom |
|---|---|---|

## Practice
Run a 30-minute tabletop test each year: "the database backup was found on a public link".
