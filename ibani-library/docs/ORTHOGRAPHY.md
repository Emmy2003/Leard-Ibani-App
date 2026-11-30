# Ibani Orthography Decisions

Fill this in with native speakers and a linguist BEFORE collecting data at scale. Inconsistent spelling is the biggest threat to model quality.

Ibani is tonal and has strict vowel harmony, so decisions about tone marking matter.

## Open decisions

| # | Decision | Options | Chosen | Decided by / date |
|---|----------|---------|--------|-------------------|
| 1 | Reference standard | 2024 NT spelling / 2005 dictionary / community-agreed | | |
| 2 | Tone marking in `ibani` column | none / marked everywhere / marked only to disambiguate | | |
| 3 | Special characters (e.g. dotted vowels) | Unicode precomposed / base + combining | | |
| 4 | Capitalisation and punctuation | | | |
| 5 | Dialect labels (Bonny, Opobo, Finima, Nkoro, ...) | agreed list for `dialect` field | | |
| 6 | Handling of loanwords | | | |

## Leads to follow (do FIRST)

- A 2013 news report ([Tide News](https://www.thetidenewsonline.com/2013/03/lg-chairmen-set-to-develop-ibani-language-curriculum), SRC-009) says the Federal Government approved an Ibani orthography. Ask the Rivers Readers Project and the Rivers State Ministry of Education for the official document, then record it as decision #1 above.

## Normalisation rules

- Store all text as Unicode NFC.
- `ibani` column = standard spelling. `tone_marked` (lexicon) = optional tone-marked form.
- Record disagreements in `notes` and set `status = needs_review`.

## Approved dialect values

(add once decided in #5)
