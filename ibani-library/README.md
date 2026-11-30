# Ibani Library

An open, community-governed collection of Ibani (ISO 639-3: `iby`) language data: a lexicon, everyday phrases, English parallel sentences, and audio recordings. Built by Apex to power **Learn Ibani**.

> **Not to be confused with Iban** (ISO `iba`, Sarawak/Malaysia). Datasets named "iban" are a different language.

## Layout

```
data/
  sources.csv              every source we draw from + its licence/permission status
  lexicon/lexicon.csv      word-level entries (dictionary-style)
  phrases/phrases.csv      everyday phrases used in lessons
  parallel/parallel.csv    Ibani <-> English sentence pairs (for translation models)
  audio/audio_index.csv    one row per recording (files go in data/audio/clips/)
  consent/consents.csv     one row per speaker consent record
docs/
  ORTHOGRAPHY.md           spelling + tone-marking decisions (fill in FIRST)
  CONSENT_AND_LICENSING.md community ownership, consent, permissions
scripts/
  validate.py              checks every CSV (run before every commit)
```

## Workflow

1. Add or edit rows in the CSVs. Never invent data: every row needs a `source_id`.
2. Every row starts as `draft`, moves to `needs_review`, then `verified` only after a named native speaker (`verified_by`) approves it.
3. Run `python3 scripts/validate.py`. Fix all errors before committing.
4. Only `verified` rows are used for training or shown in the app as authoritative.

## Status values

`draft` -> `needs_review` -> `verified` (or `rejected`)

## Rules that protect the project

- No copyrighted text (e.g. the 2024 Ibani New Testament, the 2005 dictionary) goes into `data/` until `sources.csv` shows `permission_status = granted`.
- No audio is added without a matching row in `consents.csv`.
- Speakers are identified only by pseudonymous `speaker_id`. No names in the repo.
- Orthography decisions live in `docs/ORTHOGRAPHY.md`. Data that breaks them gets `needs_review`.

## Planned use

- Lessons and quizzes in the Learn Ibani app
- Fine-tuning translation (e.g. NLLB), speech recognition (e.g. Whisper) and TTS once enough verified data exists (rough starting targets: 1,000+ verified pairs, 10+ hours of audio)
