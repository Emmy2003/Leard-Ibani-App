"""Scoring for model outputs (standard library only)."""

import re
import unicodedata as ud

_PAREN = re.compile(r"\s*\([^)]*\)")
_LISTED = re.compile(r"(?:^|, )([^,]+?) \([^()]*\)")


def _norm(s):
    return ud.normalize("NFC", s).casefold()


def reference_glosses(english_field):
    """Gloss strings from a pairs.jsonl `english` field ('a; b | c')."""
    out = []
    for sense in english_field.split(" | "):
        for g in sense.split(";"):
            g = _PAREN.sub("", g).strip()
            if len(g) >= 2:
                out.append(_norm(g))
    return out


def hit_gloss(references, output):
    """True if any reference gloss appears in the output as a whole word/phrase."""
    text = _norm(output)
    return any(re.search(r"(?<!\w)" + re.escape(r) + r"(?!\w)", text) for r in references)


def listed_ibani_words(assistant_text):
    """Headwords from an english_to_ibani answer: 'Ibani words glossed “x”: a (noun), b (verb).'"""
    listing = assistant_text.split("”:", 1)[-1].strip().rstrip(".")
    return [_norm(w.strip()) for w in _LISTED.findall(listing)]


def hit_words(words, output):
    text = _norm(output)
    return any(w and re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", text) for w in words)


def is_refusal(output):
    return "i don't have" in _norm(output).replace("’", "'")
