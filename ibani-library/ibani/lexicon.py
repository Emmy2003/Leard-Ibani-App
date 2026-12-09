"""Read-only access to the cleaned lexicon (data/lexicon.jsonl)."""

import json
import re
from collections import defaultdict
from pathlib import Path

from .text import clean, search_key, strip_tones

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "lexicon.jsonl"


class Lexicon:
    """Look words up from Ibani to English and back.

    By default only entries with quality == "ok" are loaded; pass
    quality="all" to include entries flagged for review.
    """

    def __init__(self, entries):
        self.entries = list(entries)
        self._exact = defaultdict(list)
        self._plain = defaultdict(list)
        self._key = defaultdict(list)
        for e in self.entries:
            self._exact[e["headword"].casefold()].append(e)
            self._plain[strip_tones(e["headword"]).casefold()].append(e)
            self._key[e["search_key"]].append(e)

    @classmethod
    def load(cls, path=DEFAULT_PATH, quality="ok"):
        with open(path, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
        if quality != "all":
            rows = [r for r in rows if r["quality"] == quality]
        return cls(rows)

    def __len__(self):
        return len(self.entries)

    def lookup(self, word):
        """Entries for an Ibani word. Tries exact spelling (tones and dots), then
        tones ignored, then a plain-keyboard match with tones and dots ignored."""
        w = clean(word)
        for index, key in (
            (self._exact, w.casefold()),
            (self._plain, strip_tones(w).casefold()),
            (self._key, search_key(w)),
        ):
            if key in index:
                return list(index[key])
        return []

    def search_english(self, text, limit=20):
        """Entries whose English gloss contains `text` as a whole word or phrase.
        Glosses that equal the query come first."""
        q = clean(text).casefold()
        if not q:
            return []
        pattern = re.compile(r"(?<!\w)" + re.escape(q) + r"(?!\w)")
        exact, partial = [], []
        for e in self.entries:
            gl = [g.casefold() for g in e["glosses"]]
            if q in gl:
                exact.append(e)
            elif any(pattern.search(g) for g in gl):
                partial.append(e)
        return (exact + partial)[:limit]
