"""Build the Ibani library from the source repositories.

    python -m ibani.build --dictionary-db sources/dictionary.db \
        --dictionary-json sources/IbaniDictionary.json \
        --songs-js sources/ibaniSongs.js --out .

Standard library only. Song lyrics are never read into the output: only the
catalog fields (title, artist, category, year, duration, video id) are kept.
"""

import argparse
import csv
import hashlib
import json
import re
import sqlite3
import unicodedata as ud
from collections import Counter, defaultdict
from pathlib import Path

from .parse import POS_LABELS, REVIEW_FLAGS, normalize_pos, parse_meaning, quality_flags
from .text import clean, search_key

SPLITS = (("train", 90), ("valid", 95), ("test", 100))  # cumulative percent


# ---------------------------------------------------------------- helpers

def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bucket(key):
    """Deterministic 0-99 bucket so every spelling variant of a word shares a split."""
    return int(hashlib.sha1(key.encode("utf-8")).hexdigest(), 16) % 100


def split_of(key):
    b = bucket(key)
    return next(name for name, upper in SPLITS if b < upper)


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def make_entry(row_id, headword, pos_raw, meaning_raw, source):
    headword = clean(headword)
    meaning_raw = clean(meaning_raw)
    pos = normalize_pos(pos_raw)
    glosses, xrefs, notes = parse_meaning(meaning_raw)
    flags = quality_flags(headword, pos, glosses, notes, meaning_raw)
    return {
        "id": f"iby-{row_id:05d}",
        "headword": headword,
        "search_key": search_key(headword),
        "is_phrase": " " in headword,
        "pos": pos,
        "pos_label": POS_LABELS.get(pos),
        "glosses": glosses,
        "meaning_raw": meaning_raw,
        "xrefs": xrefs,
        "editor_notes": notes,
        "flags": flags,
        "quality": "review" if set(flags) & REVIEW_FLAGS else "ok",
        "source": source,
        "src_row": row_id,
    }


# ---------------------------------------------------------------- sources

def read_dictionary_db(path):
    con = sqlite3.connect(path)
    rows = con.execute("SELECT rowid, Ibani_word, Pos, Meaning FROM ibani_dictionary ORDER BY rowid").fetchall()
    con.close()
    return rows


def read_dictionary_json(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [(int(k), v.get("Ibani", ""), v.get("Pos", ""), v.get("Meaning", "")) for k, v in data.items()]


def read_songs_catalog(path):
    """Catalog fields only. Lyrics are intentionally skipped."""
    text = Path(path).read_text(encoding="utf-8")
    songs = []
    for block in re.split(r"\n  \{\n", text)[1:]:
        head = block.split("lyrics:")[0]
        rec = dict(re.findall(r"^\s{4}(\w+):\s*'((?:[^'\\]|\\.)*)'", head, re.M))
        if "title" in rec:
            rec = {k: v.replace("\\'", "'") for k, v in rec.items()}
            rec["url"] = f"https://www.youtube.com/watch?v={rec['youtubeId']}" if "youtubeId" in rec else None
            songs.append(rec)
    return songs


# ---------------------------------------------------------------- lexicon

def build_lexicon(db_rows, json_rows):
    entries, dropped_empty, seen, dup = [], [], set(), 0
    for rid, word, pos, meaning in db_rows:
        if not clean(word) or not clean(meaning):
            dropped_empty.append({"src_row": rid, "headword": word, "pos": pos, "meaning": meaning,
                                  "reason": "empty headword or meaning"})
            continue
        e = make_entry(rid, word, pos, meaning, "dictionary.db")
        sig = (e["headword"].casefold(), e["pos"], e["meaning_raw"].casefold())
        if sig in seen:
            dup += 1
            continue
        seen.add(sig)
        entries.append(e)

    known = {e["search_key"] for e in entries}
    json_only = []
    for rid, word, pos, meaning in json_rows:
        if not clean(word):
            continue
        e = make_entry(rid, word, pos, meaning, "IbaniDictionary.json")
        if e["search_key"] in known:
            continue
        reasons = list(e["flags"])
        if clean(pos).lower() == "nill" or clean(meaning).lower() == "nill":
            reasons.append("pdf_fragment")
        e["flags"] = reasons
        e["id"] = f"iby-json-{rid:05d}"
        json_only.append(e)
    return entries, json_only, dropped_empty, dup


def group_by_headword(entries):
    groups = defaultdict(list)
    for e in entries:
        groups[e["headword"].casefold()].append(e)
    return groups


# ---------------------------------------------------------------- training data

TEMPLATES_WORD = [
    "What does the Ibani word “{w}” mean in English?",
    "Translate the Ibani word “{w}” into English.",
    "In Ibani, what is the meaning of “{w}”?",
]
TEMPLATES_PHRASE = [
    "What does the Ibani expression “{w}” mean in English?",
    "Translate the Ibani expression “{w}” into English.",
]
TEMPLATES_REVERSE = [
    "How do you say “{g}” in Ibani?",
    "Which Ibani words mean “{g}”?",
]
_PAREN = re.compile(r"\s*\([^)]*\)")


def pick(templates, key):
    return templates[int(hashlib.sha1(key.encode()).hexdigest(), 16) % len(templates)]


def describe(group):
    """One answer line per sense, e.g. 'noun: forked stick'."""
    return [f"{e['pos_label'] or e['pos']}: {'; '.join(e['glosses'])}" for e in group]


def build_training(entries):
    ok = [e for e in entries if e["quality"] == "ok"]
    pairs, chats = [], []

    for _, group in sorted(group_by_headword(ok).items()):
        head = group[0]["headword"]
        key = group[0]["search_key"]
        split = split_of(key)
        senses = describe(group)
        pairs.append({
            "id": group[0]["id"], "split": split, "ibani": head,
            "english": " | ".join("; ".join(e["glosses"]) for e in group),
            "pos": [e["pos"] for e in group], "source": "dictionary.db",
        })
        tpl = pick(TEMPLATES_PHRASE if group[0]["is_phrase"] else TEMPLATES_WORD, head)
        if len(senses) == 1:
            answer = f"“{head}” means: {senses[0]}."
        else:
            answer = f"“{head}” has {len(senses)} meanings: " + " ".join(
                f"({i}) {s}." for i, s in enumerate(senses, 1))
        chats.append({
            "id": group[0]["id"], "split": split, "task": "ibani_to_english",
            "messages": [{"role": "user", "content": tpl.format(w=head)},
                         {"role": "assistant", "content": answer}],
        })

    # English -> Ibani: only for short, unambiguous glosses, listing *every* Ibani
    # word that shares the gloss so the model never learns a false one-to-one mapping.
    by_gloss = defaultdict(list)
    for e in ok:
        for g in e["glosses"]:
            plain = _PAREN.sub("", g).strip().casefold()
            if plain and len(plain.split()) <= 3 and not e["is_phrase"]:
                by_gloss[plain].append(e)
    for gloss, es in sorted(by_gloss.items()):
        words = sorted({e["headword"]: e for e in es}.values(), key=lambda e: e["headword"])
        if not 1 <= len(words) <= 5:
            continue
        # gloss-level split: a gloss goes where its first Ibani word's key goes
        split = split_of(words[0]["search_key"])
        listing = ", ".join(f"{e['headword']} ({e['pos_label'] or e['pos']})" for e in words)
        chats.append({
            "id": f"rev-{hashlib.sha1(gloss.encode()).hexdigest()[:10]}", "split": split,
            "task": "english_to_ibani",
            "messages": [{"role": "user", "content": pick(TEMPLATES_REVERSE, gloss).format(g=gloss)},
                         {"role": "assistant", "content": f"Ibani words glossed “{gloss}”: {listing}."}],
        })
    return pairs, chats


# ---------------------------------------------------------------- teaching

THEMES = {
    "days_of_the_week": ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"],
    "family_and_people": ["father", "mother", "brother", "sister", "grandfather", "grandmother",
                          "great-grandmother", "son", "daughter", "husband", "wife", "child",
                          "children", "friend", "relation", "namesake", "baby", "male", "female"],
    "body": ["head", "ear", "nose", "eye", "mouth", "tooth", "hair", "neck", "shoulder", "chest",
             "belly", "abdomen", "back", "hips", "jaw", "breast", "thumb", "middle finger", "body",
             "skin", "blood", "bone", "waist", "flesh", "sweat", "gum"],
    "nature_and_weather": ["water", "rain", "sun", "star", "sand", "mud", "fire", "smoke", "ocean",
                           "creek", "land", "tree", "rainbow", "night", "morning", "yesterday",
                           "storm", "valley", "rock", "forest", "dew", "harmattan", "flower"],
    "animals": ["fish", "bird", "dog", "cow", "pig", "snake", "rat", "elephant", "horse", "bee",
                "squirrel", "sheep", "cobra", "whale", "cock", "bedbug", "grasshopper", "locust"],
    "food_and_farm": ["egg", "salt", "honey", "milk", "onions", "pineapple", "mango", "sugarcane",
                      "groundnuts", "corn", "plantain", "fufu", "farm", "butter", "kola-nut"],
}


def theme_tables(entries):
    ok = [e for e in entries if e["quality"] == "ok"]
    by_gloss = defaultdict(list)
    for e in ok:
        for g in e["glosses"]:
            by_gloss[_PAREN.sub("", g).strip().casefold()].append(e)
    tables, missing = {}, defaultdict(list)
    for theme, words in THEMES.items():
        rows = []
        for w in words:
            hits = by_gloss.get(w, [])
            if not hits:
                missing[theme].append(w)
            for e in sorted({h["headword"]: h for h in hits}.values(), key=lambda h: h["headword"]):
                rows.append({"english": w, "ibani": e["headword"], "pos": e["pos_label"] or e["pos"],
                             "full_meaning": "; ".join(e["glosses"])})
        tables[theme] = rows
    tables["numbers"] = [
        {"english": "; ".join(e["glosses"]), "ibani": e["headword"], "pos": "numeral",
         "full_meaning": "; ".join(e["glosses"])}
        for e in sorted(ok, key=lambda e: e["headword"]) if e["pos"] == "num."]
    tables["exclamations"] = [
        {"english": "; ".join(e["glosses"]), "ibani": e["headword"], "pos": e["pos_label"],
         "full_meaning": "; ".join(e["glosses"])}
        for e in sorted(ok, key=lambda e: e["headword"]) if e["pos"] in ("excl.", "int.")]
    return tables, missing


def write_lessons(path, tables, missing):
    lines = ["# Ibani starter word lists", "",
             "Auto-selected from the cleaned dictionary by exact English gloss. "
             "**Check each list with a fluent speaker before using it in class**: "
             "a word can appear under more than one meaning, and some headwords in the "
             "source dictionary carry no tone marks.", ""]
    for theme, rows in tables.items():
        lines += [f"## {theme.replace('_', ' ').title()}", ""]
        if not rows:
            lines += ["_No matching entries._", ""]
            continue
        lines += ["| English | Ibani | Type | Full dictionary meaning |", "|---|---|---|---|"]
        for r in rows:
            cells = [c.replace("|", "\\|") for c in (r["english"], r["ibani"], r["pos"] or "", r["full_meaning"])]
            lines.append("| " + " | ".join(cells) + " |")
        if missing.get(theme):
            lines += ["", f"_No dictionary match for: {', '.join(missing[theme])}._"]
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_flashcards(path, entries):
    ok = [e for e in entries if e["quality"] == "ok"]
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Front", "Back", "Type", "Tags"])
        for _, group in sorted(group_by_headword(ok).items()):
            back = group[0]["glosses"] and "; ".join(group[0]["glosses"])
            if len(group) > 1:
                back = " / ".join(f"({i}) {'; '.join(e['glosses'])}" for i, e in enumerate(group, 1))
            types = ", ".join(dict.fromkeys(e["pos_label"] or e["pos"] for e in group))
            tag = "phrase" if group[0]["is_phrase"] else "word"
            w.writerow([group[0]["headword"], back, types, f"ibani {tag}"])


def orthography_report(entries):
    heads = [e["headword"] for e in entries]
    base, marks = Counter(), Counter()
    for h in heads:
        for ch in ud.normalize("NFD", h.casefold()):
            if ud.combining(ch):
                marks[ch] += 1
            elif ch.isalpha():
                base[ch] += 1
    toned = sum(1 for h in heads if any(c in ud.normalize("NFD", h) for c in ("́", "̄", "̀", "̈")))
    dotted = Counter()
    for h in heads:
        d = ud.normalize("NFD", h.casefold())
        for i, ch in enumerate(d[:-1]):
            if d[i + 1] == "̣" and ch.isalpha():
                dotted[ch] += 1
    digraphs = {dg: sum(1 for h in heads if dg in ud.normalize("NFC", h.casefold()))
                for dg in ("gb", "kp", "gh", "ny", "ng", "kw", "gw", "ch", "sh")}
    return {"headwords": len(heads), "base_letters": dict(sorted(base.items())),
            "dot_below_letters": dict(sorted(dotted.items())),
            "tone_marks": {f"U+{ord(k):04X}": v for k, v in marks.items() if k != "̣"},
            "headwords_with_tone_mark": toned, "digraph_headword_counts": digraphs}


def write_orthography(path, rep):
    pct = 100 * rep["headwords_with_tone_mark"] / rep["headwords"]
    lines = [
        "# Ibani writing system: what the data shows", "",
        "Generated from the cleaned dictionary headwords. These are **observations about the "
        "spelling in the data**, not a linguistic analysis; confirm details with Ibani speakers "
        "and the printed dictionary.", "",
        "Background from the source repositories: Ibani (ISO 639-3 `iby`) is an Ijoid language "
        "spoken in Bonny and Opobo/Nkoro, Rivers State, Nigeria (dictionary README); the music "
        "app README describes a 9-vowel system with dot-below vowels and the labial-velar "
        "digraphs `gb` and `kp`.", "",
        "## Letters found", "",
        f"- Base letters: `{' '.join(rep['base_letters'])}`",
        f"- Letters carrying a dot below: `{' '.join(k + chr(0x323) for k in rep['dot_below_letters'])}` "
        "(the vowels ẹ ị ọ ụ and the consonant ḅ are frequent; ạ and ḍ occur only once each "
        "and may be typing errors in the source)",
        f"- Headwords with a tone mark: {rep['headwords_with_tone_mark']} of {rep['headwords']} ({pct:.0f}%). "
        "The remaining headwords carry no mark; the data cannot show whether they are unmarked "
        "or genuinely toneless. Marks used: acute (U+0301) and macron (U+0304).", "",
        "| Dot-below letter | Headwords |", "|---|---|"]
    lines += [f"| {k}{chr(0x323)} | {v} |" for k, v in rep["dot_below_letters"].items()]
    lines += ["", "## Digraph frequency (headwords containing the sequence)", "",
              "| Sequence | Headwords |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in rep["digraph_headword_counts"].items()]
    lines += ["", "A count of 0 means the sequence does not occur in the dictionary headwords.", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dictionary-db", required=True)
    ap.add_argument("--dictionary-json")
    ap.add_argument("--songs-js")
    ap.add_argument("--out", default=".")
    ap.add_argument("--commits-file", help="optional text file recording source repo commit hashes")
    a = ap.parse_args(argv)
    out = Path(a.out)
    data = out / "data"

    db_rows = read_dictionary_db(a.dictionary_db)
    json_rows = read_dictionary_json(a.dictionary_json) if a.dictionary_json else []
    entries, json_only, dropped, dup = build_lexicon(db_rows, json_rows)

    write_jsonl(data / "lexicon.jsonl", entries)
    cols = ["id", "headword", "search_key", "pos", "pos_label", "glosses", "xrefs", "quality", "flags"]
    with open(data / "lexicon.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for e in entries:
            w.writerow([e["id"], e["headword"], e["search_key"], e["pos"], e["pos_label"] or "",
                        "; ".join(e["glosses"]),
                        "; ".join(f"{x['type']}:{x['target']}" for x in e["xrefs"]),
                        e["quality"], ",".join(e["flags"])])
    write_jsonl(data / "review" / "flagged.jsonl", [e for e in entries if e["quality"] == "review"])
    write_jsonl(data / "review" / "json_only.jsonl", json_only)
    write_jsonl(data / "review" / "dropped_empty.jsonl", dropped)

    pairs, chats = build_training(entries)
    for name, _ in SPLITS:
        write_jsonl(data / "pairs" / f"{name}.jsonl", [p for p in pairs if p["split"] == name])
        write_jsonl(data / "instructions" / f"{name}.jsonl", [c for c in chats if c["split"] == name])

    tables, missing = theme_tables(entries)
    (out / "teaching").mkdir(parents=True, exist_ok=True)
    write_lessons(out / "teaching" / "starter_lessons.md", tables, missing)
    write_flashcards(out / "teaching" / "flashcards_anki.csv", entries)
    rep = orthography_report(entries)
    write_orthography(out / "teaching" / "orthography.md", rep)

    songs = read_songs_catalog(a.songs_js) if a.songs_js else []
    (data / "songs_catalog.json").write_text(json.dumps(songs, ensure_ascii=False, indent=2), encoding="utf-8")

    sources = {"dictionary.db": a.dictionary_db, "IbaniDictionary.json": a.dictionary_json,
               "ibaniSongs.js": a.songs_js}
    commits = Path(a.commits_file).read_text(encoding="utf-8") if a.commits_file and Path(a.commits_file).exists() else None
    prov = {"files": {k: {"sha256": sha256(v)} for k, v in sources.items() if v}, "source_commits": commits}
    (data / "PROVENANCE.json").write_text(json.dumps(prov, indent=2), encoding="utf-8")

    flags = Counter(f for e in entries for f in e["flags"])
    report = {
        "dictionary_db_rows": len(db_rows), "exact_duplicates_dropped": dup,
        "dropped_empty": len(dropped), "lexicon_entries": len(entries),
        "distinct_headwords": len(group_by_headword(entries)),
        "quality_ok": sum(e["quality"] == "ok" for e in entries),
        "quality_review": sum(e["quality"] == "review" for e in entries),
        "flag_counts": dict(flags), "json_rows": len(json_rows), "json_only_for_review": len(json_only),
        "pairs": len(pairs), "instructions": len(chats),
        "instructions_by_task": dict(Counter(c["task"] for c in chats)),
        "split_sizes": {n: sum(p["split"] == n for p in pairs) for n, _ in SPLITS},
        "songs_in_catalog": len(songs), "flashcards": len(group_by_headword([e for e in entries if e["quality"] == "ok"])),
        "theme_rows": {k: len(v) for k, v in tables.items()},
        "theme_words_without_match": {k: v for k, v in missing.items()},
    }
    (data / "BUILD_REPORT.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
