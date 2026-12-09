"""A dictionary-grounded Ibani helper. No model, no GPU: every answer comes from the lexicon.

    python -m ibani.assistant            # chat in the terminal
    python -m ibani.assistant "what does abana mean"

It looks words up; it does not generate Ibani. When a word isn't in the dictionary
it says so instead of guessing.
"""

import re
import sys

from .lexicon import Lexicon
from .text import clean

_SAY = re.compile(r"^(?:how (?:do|would) (?:you|i) say|ibani (?:word )?for|what is the ibani (?:word )?for|translate)\s+(.+?)(?:\s+(?:in|into|to)\s+ibani)?\??$", re.I)
_MEAN = re.compile(r"^(?:what (?:does|is)|meaning of|define)\s+(.+?)(?:\s+mean(?:s|ing)?)?\??$", re.I)
_QUOTES = "“”\"'‘’`"


def _strip(s):
    return clean(s).strip(_QUOTES + " .?!")


def senses(entries):
    return [f"{e['pos_label'] or e['pos']}: {'; '.join(e['glosses'])}" for e in entries]


def _group(entries):
    out = {}
    for e in entries:
        out.setdefault(e["headword"], []).append(e)
    return out


class Assistant:
    def __init__(self, lexicon=None):
        self.lex = lexicon or Lexicon.load()

    def ibani_to_english(self, word):
        hits = self.lex.lookup(word)
        if not hits:
            return f"I don't have “{word}” in my Ibani dictionary, so I can't tell you what it means."
        lines = []
        for head, group in _group(hits).items():
            ss = senses(group)
            lines.append(f"“{head}” means: {ss[0]}." if len(ss) == 1 else
                         f"“{head}” has {len(ss)} meanings: " + " ".join(f"({i}) {s}." for i, s in enumerate(ss, 1)))
        if any(e["xrefs"] for e in hits):
            refs = "; ".join(f"{x['type']} {x['target']}" for e in hits for x in e["xrefs"])
            lines.append(f"Related entries: {refs}.")
        return "\n".join(lines)

    def english_to_ibani(self, text):
        hits = self.lex.search_english(text, limit=8)
        if not hits:
            return f"I couldn't find an Ibani word glossed “{text}” in my dictionary."
        parts = [f"{e['headword']} ({e['pos_label'] or e['pos']}: {'; '.join(e['glosses'])})" for e in hits]
        return f"Ibani entries for “{text}”: " + "; ".join(parts) + "."

    def gloss_sentence(self, text):
        """Word-by-word glosses. This is a lookup aid, not a translation."""
        toks = [t for t in re.split(r"\s+", _strip(text)) if t]
        lines, missing = [], []
        for t in toks:
            hits = self.lex.lookup(_strip(t))
            if hits:
                lines.append(f"{t}: " + " / ".join(dict.fromkeys("; ".join(e["glosses"]) for e in hits)))
            else:
                missing.append(t)
                lines.append(f"{t}: (not in dictionary)")
        note = "Word-by-word lookup only, not a translation; Ibani grammar and tone change how words combine."
        if missing:
            note += f" Not found: {', '.join(missing)}."
        return "\n".join(lines + [note])

    def respond(self, message):
        m = clean(message)
        if not m:
            return "Ask me what an Ibani word means, or how to say an English word in Ibani."
        if (g := _SAY.match(m)):
            return self.english_to_ibani(_strip(g.group(1)))
        if (g := _MEAN.match(m)):
            return self.ibani_to_english(_strip(g.group(1)))
        words = _strip(m).split()
        if len(words) == 1:
            if self.lex.lookup(words[0]):
                return self.ibani_to_english(words[0])
            return self.english_to_ibani(words[0])
        return self.gloss_sentence(m)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    bot = Assistant()
    if argv:
        print(bot.respond(" ".join(argv)))
        return
    print(f"Ibani helper ({len(bot.lex)} dictionary entries). Ctrl-D to quit.")
    try:
        while True:
            print(bot.respond(input("> ")))
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
