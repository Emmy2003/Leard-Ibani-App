# Consent, Ownership and Licensing

This is a working checklist, not legal advice. Have a lawyer review before launch.

## 1. Community ownership (decide early)
- [ ] Who owns the dataset? (Apex, a community trust, joint?)
- [ ] Who may use it, and for what? (research, commercial, app only)
- [ ] Output licence for original data (e.g. CC BY-SA, or a custom community licence)
- [ ] Engage Bonny and Opobo/Nkoro community leaders and elders before public release

## 2. Speaker consent (required for every recording)
Each speaker signs (or records verbal consent for) a form that states: what is recorded, how it is used (app, model training), whether it is shared publicly, and that they can withdraw. Record it in `data/consent/consents.csv`; set `withdrawn = yes` if they withdraw, and remove their audio.

## 3. Third-party sources
Do not copy into `data/` until `sources.csv` shows `permission_status = granted`.

| Source | Action |
|--------|--------|
| Ibani New Testament 2024 | Contact Luke Initiative / The Seed Company for written permission |
| A Dictionary of Ibani (2005) | Contact authors/publisher |
| GRN audio | Review GRN terms of use |
| Koeler glossaries (1843, 1848) | Verify public-domain status |

## 4. Privacy
- Pseudonymous `speaker_id` only; no names, phone numbers or exact addresses in the repo.
- Keep signed forms outside the repo; reference them via `signed_form_ref`.
