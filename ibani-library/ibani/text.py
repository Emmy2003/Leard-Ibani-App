"""Unicode helpers for Ibani orthography.

The source dictionary mixes precomposed and decomposed characters, so every
string is normalised to NFC before it is compared or stored. Tone is written
with combining marks (acute and macron appear in the data); vowels and 'b'
carry a dot below (e.g. ẹ ị ọ ụ ḅ), which is part of the spelling, not tone.
"""

import re
import unicodedata as ud

# Combining marks treated as tone. Dot below (U+0323) is deliberately absent.
TONE_MARKS = frozenset({"̀", "́", "̂", "̄", "̌", "̈"})
DOT_BELOW = "̣"

_WS = re.compile(r"\s+")


def clean(s):
    """NFC-normalise, turn non-breaking spaces into spaces, collapse whitespace."""
    return _WS.sub(" ", ud.normalize("NFC", s or "").replace(" ", " ")).strip()


def _drop(s, marks):
    return ud.normalize("NFC", "".join(c for c in ud.normalize("NFD", s) if c not in marks))


def strip_tones(s):
    """Remove tone marks but keep dot-below letters (ábá -> aba, ẹ́ -> ẹ)."""
    return _drop(clean(s), TONE_MARKS)


def strip_dots(s):
    """Remove dot-below marks (ọ -> o, ḅ -> b)."""
    return _drop(clean(s), {DOT_BELOW})


def search_key(s):
    """Lower-case key with tones and dots removed, so plain-keyboard input matches."""
    return strip_dots(strip_tones(s)).casefold()


def has_pua(s):
    """True if the string holds Private Use Area characters (a PDF-extraction artefact)."""
    return any(0xE000 <= ord(c) <= 0xF8FF for c in s or "")
