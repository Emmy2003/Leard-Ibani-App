# 09. Vendors (Processors) and Cross-Border Transfers

A processor handles personal data on our behalf. Each needs a **written data processing agreement** (most big providers have one to accept online), the right security, and a way to delete our data. Fill in the real names when chosen.

| Vendor | What for | Data | Where the data sits | Agreement | Status |
|---|---|---|---|---|---|
| [Hosting for API] (for example Render, Fly.io, a Nigerian host) | Runs the API | Everything the API handles | [region] | [DPA link] | To choose |
| [PostgreSQL provider] (may be same as host) | Database | All accounts and progress | [region] | [DPA link] | To choose |
| [Email provider] (for example Brevo, Postmark, SES, Zoho) | Sends codes and reminders | Recipient email, message | [region] | [DPA link] | To choose |
| [Static site host] (Netlify, Vercel, Cloudflare Pages) | Serves the app files | Visitor network address in their logs | [region] | [DPA link] | To choose |
| Google (sign in, YouTube) | Social sign in; videos | Name, email, ID if user chooses; YouTube cookies | United States and others | Google's terms | Optional |
| Meta (Facebook sign in) | Social sign in | Name, ID; email only if the user shares it | United States and others | Meta's terms | Optional |
| LinkedIn | Social sign in | Name, email, verified flag | United States and others | LinkedIn's terms | Optional |
| GitHub | Code and CI | No personal data | United States | GitHub terms | Active |

## Cross-border rules (NDPA Part VIII)
Personal data may leave Nigeria only if:
1. the receiving country or organisation has adequate data protection, or
2. we have proper safeguards in place (contract terms, binding rules), or
3. the user has consented after being told the risk, or another listed ground applies.
Schedule 5 of the GAID explains how to judge adequacy while the NDPC has not yet listed countries [confirm the current list at ndpc.gov.ng].

**Practical steps**
- Prefer a host region in Nigeria or Africa when quality and price allow. If not, document why and rely on the provider's agreement.
- Keep a copy of each agreement and the date accepted.
- Tell users in the Privacy Notice that some providers store data abroad (it does).
- Review this list every 6 months and before adding any vendor.

## Choosing a new vendor (checklist)
- [ ] Encrypts data in transit and at rest
- [ ] Offers a data processing agreement
- [ ] Says where data is stored and lets us choose a region
- [ ] Tells us of breaches without delay (we need to meet 72 hours)
- [ ] Lets us delete or export all our data
- [ ] Added to 07 and the Privacy Notice
