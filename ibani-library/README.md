# Ibani Library

A cleaned, reproducible Ibani (ISO 639-3 `iby`) lexicon with training data for language models and starter material for teaching. Standard-library Python only.

## What is in it

| Path | Contents |
|---|---|
| `data/lexicon.jsonl` / `lexicon.csv` | 2,850 dictionary entries (2,718 distinct headwords), normalised, with parsed glosses and quality flags. 2,713 are `quality: ok`. |
| `data/pairs/{train,valid,test}.jsonl` | One Ibani → English record per headword (homographs merged), `ok` entries only. 2,585 records, split 90/5/5. |
| `data/instructions/{train,valid,test}.jsonl` | Chat-format fine-tuning examples (`ibani_to_english`, `english_to_ibani`). |
| `data/review/` | Entries a human should check: `flagged.jsonl` (137 suspect entries), `json_only.jsonl` (147 rows found only in the older JSON), `dropped_empty.jsonl`. |
| `data/songs_catalog.json` | 55 song records: title, artist, category, year, video link. **No lyrics.** |
| `teaching/flashcards_anki.csv` | One flashcard per headword (Front, Back, Type, Tags). |
| `teaching/starter_lessons.md` | Word lists: numbers, days, family, body, nature, animals, food, exclamations. |
| `teaching/orthography.md` | Letters, dot-below letters, tone marks and digraphs actually found in the data. |
| `data/BUILD_REPORT.json`, `PROVENANCE.json` | Counts, flag totals, source file hashes and repo commits. |

## Sources

| Source | Used for |
|---|---|
| `Tamuno-omi/Ibani-dictionary` → `dictionary.db` | Main lexicon (2,852 rows). |
| same repo → `IbaniDictionary.json` | Older, noisier extraction (1,356 rows, PDF/OCR damage). Cross-check only. |
| `williampepple1/ibani_music` → `ibaniSongs.js` | Song catalog fields only. |
| `williampepple1/ibani-tts`, `KuthumiPepple/Ibani` | **No word data.** The TTS repo holds scripts that point at Bible text and audio elsewhere; the Android repo is an app skeleton with no word lists. |

Exact commits are in `sources/COMMITS.txt`. Rebuild with `scripts/fetch_sources.sh` or `python3 -m ibani.build --help`.

## Using it

```python
from ibani import Lexicon
lex = Lexicon.load()                 # quality == "ok" only; quality="all" to include flagged
lex.lookup("abana")                  # exact, then tones ignored, then plain-keyboard match
lex.search_english("shoulder")
```

Run the tests with `python3 -m unittest discover -s tests`.

## Assistant and model

- `python -m ibani.assistant` is a chat helper that answers only from the dictionary (word meanings, English → Ibani, word-by-word lookup) and says so when a word is missing. It does not generate Ibani.
- `ibani/finetune/` is a LoRA fine-tuning kit for a small open model, with a held-out evaluation. It is untested end to end because it needs a GPU. See `MODEL_TRAINING.md` for how to run it and what the model can and can't do.

## Cleaning applied

- Unicode normalised to NFC (1,595 of 2,852 headwords were not).
- `search_key` field: lower-case, tones and dots removed, so `ḅupiri` is found by typing `bupiri`.
- Meanings split into `glosses`; `(cf. …)`, `(= …)`, `(see …)` moved to `xrefs`; `[?]`-style editor notes moved to `editor_notes`.
- Exact duplicates dropped (2). Homographs kept as separate entries and merged per headword in training data.
- An entry is flagged `review` (and kept **out of the training files**) if it has a Private Use character, an editor note, a mid-word capital (typical OCR error), unexpected characters in the headword, a very long or example-like gloss, or an unrecognised part-of-speech code.
- Train/valid/test split is by `search_key`, so tone variants of a word never straddle splits.
- English → Ibani prompts are generated only for short glosses with five or fewer matching Ibani words, and list all of them, so the model doesn't learn a false one-to-one mapping.

## Limits you should know about

- **A dictionary is not a corpus.** This teaches words, not sentences. For a model that writes fluent Ibani you need running text (stories, news, scripture, transcribed speech). The instruction data is templated, so treat it as seed data and mix it with real text.
- **Part-of-speech names** (`pos_label`) are my reading of the dictionary's abbreviations, for example `v.a.` as "adjectival verb". Check them against the dictionary's own key.
- **Tone:** 89% of headwords carry a tone mark, 11% do not; the data cannot say whether the unmarked ones are toneless or just unmarked.
- **Starter lessons** are matched automatically by exact English gloss. Have a fluent speaker review them before teaching.

## Licensing: read before publishing or training a public model

- The dictionary repo has no licence file, and its README links to Roger Blench's Ibani–English dictionary PDF, which is the original work behind the data. The Learn Ibani project owner reports verbal permission from the rights holder or an authorized representative for app-specific redistribution, and fluent-speaker review, confirmed on 2026-11-30. This is not an open licence for general redistribution or model training; keep permission details privately and use only entries with `quality: ok`.
- Song lyrics are the artists' works and were deliberately left out.
- `source` and `src_row` on every entry let you trace it back to the origin.
