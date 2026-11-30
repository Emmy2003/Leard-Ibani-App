# 10. NDPA Compliance Checklist and Open Actions

Status as of 28 Nov 2026. Sources used: NDPA 2023, NDPC GAID 2025 as summarised in law-firm guides (LawPavilion, Legal 500). Items marked **confirm** were not stated in the sources and need counsel or the NDPC.

| Area | Requirement | Status | Owner |
|---|---|---|---|
| Registration | Decide if Apex is a Data Controller or Processor of Major Importance (DCPMI) and which level (Ultra-High, Extra-High, Ordinary-High). If yes, register with the NDPC and notify changes within 60 days. **Confirm thresholds and fees** | Open | Management |
| DPO | Appoint a DPO (internal or external). Needed for DCPMIs; we appoint anyway | Open | Management |
| Policies | Data protection policy, privacy notice, security policy, breach plan (this pack) | Drafted | DPO |
| Lawyer review | Nigerian data protection lawyer or DPCO reviews the pack | Open | Management |
| Lawful basis | Recorded per activity (01, 07) | Done in draft | DPO |
| Privacy notice | Public, plain language, in the app | Done in draft | DPO |
| Children | Age confirmation and parent or guardian consent | Tick box built (sign up and name screen). Real parent verification not built; management to decide (08) | Management |
| User rights | Access, correction, deletion, portability, withdraw consent, complain | Built (Settings) plus 05 | Engineering |
| Breach | 72 hour notice to the NDPC, notify users when high risk | Plan written (04). Confirm the NDPC filing channel | DPO |
| DPIA | Before launch and for big changes | Drafted (08) | DPO |
| ROPA | Keep a record of processing, report semi-annually | Drafted (07) | DPO |
| Audit | Annual compliance audit; DCPMIs at Ultra-High or Extra-High level file the Compliance Audit Return by 31 March through a licensed DPCO (50% penalty on the fee if late) | Not started | DPO |
| Vendors | Agreements and transfer checks | Open until vendors chosen (09) | Engineering |
| Cross-border | Only with adequacy, safeguards or consent | Open (09) | DPO |
| Security | Controls in 03 | Mostly built. Pen test, backups test, monitoring open | Engineering |
| Training | Staff read pack yearly | Open | DPO |
| Penalties | Know the exposure. The NDPA sets fines as a share of annual turnover or a fixed naira amount. **Confirm current amounts with counsel** | n/a | Management |

## Product changes the pack depends on
1. Age and parent consent tick box at sign up (**built**; stricter parent verification is a management decision).
2. Download my data in Settings (**built**).
3. Daily clean-up job for expired codes (see 06).
4. Reminder email opt-in is separate and off by default (built: off until the user ticks it).
5. Real provider keys and vendors picked.

## Sources
- LawPavilion, NDP Act 2023 and GAID 2025 guide: https://blog.lawpavilion.com/ndp-act-2023-gaid-2025-a-comprehensive-guide-to-nigerias-new-data-protection-landscape/
- Legal 500, review of NDPA 2023 and GAID 2025: https://www.legal500.com/intelligence/nigeria/privacy/review-of-nigeria-data-protection-act-ndpa-2023-%26-gaid-2025-data-privacy-in-nigeria
- NDPC: https://ndpc.gov.ng
