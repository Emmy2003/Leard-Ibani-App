"""Parsing and quality checks for raw dictionary rows."""

import re
import unicodedata as ud

from .text import clean, has_pua

# Abbreviations as used in the source dictionary. The expansions are a reading
# of those abbreviations and should be checked against the dictionary's own key.
POS_LABELS = {
    "n.": "noun", "n.pl.": "noun (plural)", "n.p.": "noun phrase",
    "v.": "verb", "v.t.": "transitive verb", "v.i.": "intransitive verb",
    "v.cs.": "causative verb", "v.a.": "adjectival verb (be X)", "v.p.": "verb phrase",
    "v.aux": "auxiliary verb", "v.reci": "reciprocal verb",
    "a.": "adjective", "adv.": "adverb", "num.": "numeral", "pron.": "pronoun",
    "p.n.": "proper name", "excl.": "exclamation", "int.": "interjection",
    "dem.": "demonstrative", "part.": "particle", "conj.": "conjunction",
    "neg.": "negative particle", "pp.": "postposition", "intro.": "introductory word",
    "adj.": "adjective", "suff.": "suffix", "phr.": "phrase",
}

_XREF = re.compile(r"\(\s*(cf\.?|=|see)\s*([^)]*?)\s*\)", re.I)
_NOTE = re.compile(r"\[[^\]]*\]")
_XREF_TYPES = {"cf": "cf", "cf.": "cf", "=": "equals", "see": "see"}

# Flags that make an entry unsafe to feed to a model without a human look.
REVIEW_FLAGS = {"pua", "editor_note", "midword_upper", "odd_chars", "long_gloss", "unknown_pos"}


def normalize_pos(raw):
    p = clean(raw).lower()
    if p in POS_LABELS:
        return p
    if p + "." in POS_LABELS:
        return p + "."
    return p


def split_top_level(text, sep=";"):
    """Split on `sep` only outside parentheses/brackets."""
    parts, depth, cur = [], 0, []
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return [g for g in (clean(p) for p in parts) if g]


def parse_meaning(raw):
    """Return (glosses, xrefs, editor_notes) from a raw meaning string."""
    text = clean(raw)
    notes = _NOTE.findall(text)
    text = clean(_NOTE.sub("", text))
    xrefs = [{"type": _XREF_TYPES[t.lower()], "target": clean(x)} for t, x in _XREF.findall(text)]
    text = clean(_XREF.sub("", text))
    return split_top_level(text), xrefs, [clean(n) for n in notes]


def quality_flags(headword, pos, glosses, notes, meaning_raw):
    flags = []
    if has_pua(headword) or has_pua(meaning_raw):
        flags.append("pua")
    if notes:
        flags.append("editor_note")
    # OCR often turns ọ into O; real names only capitalise the first letter of a word.
    if any(any(c.isupper() for c in tok[1:]) for tok in headword.split()):
        flags.append("midword_upper")
    if _has_odd_chars(headword):
        flags.append("odd_chars")
    if any(len(g.split()) > 12 or ":" in g for g in glosses):
        flags.append("long_gloss")
    if pos not in POS_LABELS:
        flags.append("unknown_pos")
    return flags


def _has_odd_chars(headword):
    """Headwords should hold letters, combining marks, spaces, hyphens and apostrophes only."""
    return any(
        not (c.isalpha() or c.isspace() or c in "-'" or ud.combining(c))
        for c in ud.normalize("NFC", headword)
    )
