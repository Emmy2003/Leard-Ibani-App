#!/usr/bin/env python3
"""
Builds the app's lessons from the Ibani Library.

  python3 scripts/build-content.py            # or: npm run content

Reads ibani-library/data/{phrases,lexicon,audio}/*.csv and uses ONLY rows whose
status is "verified" (approved by a named native speaker). Nothing else reaches the app.
Audio is used only when its row is verified and its consent record exists and is not withdrawn.

Lessons: phrases are grouped into units by `category`; lexicon words are grouped by `pos`.
Every 3 words become one lesson. Result goes into src/data/content.json (level 1).
If the library has no verified rows yet, content.json is left untouched (sample content stays).
"""
import csv, json, shutil, sys
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "ibani-library" / "data"
CONTENT = ROOT / "src" / "data" / "content.json"
AUDIO_OUT = ROOT / "public" / "audio"
PER_LESSON = 3


def rows(name):
    p = LIB / name
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def verified(r):
    return (r.get("status") or "").strip() == "verified" and bool((r.get("verified_by") or "").strip())


def slug(s):
    return "".join(c.lower() if c.isalnum() else "-" for c in s).strip("-") or "x"


def main():
    consents = {r["consent_id"]: r for r in rows("consent/consents.csv")}
    clips = {}
    for r in rows("audio/audio_index.csv"):
        c = consents.get(r.get("consent_id", ""))
        if verified(r) and c and (c.get("withdrawn") or "").strip().lower() not in ("1", "true", "yes"):
            clips[r["audio_id"]] = r

    items = []  # (unit title, id, ibani, english, audio_id)
    for r in rows("phrases/phrases.csv"):
        if verified(r):
            items.append((r["category"].strip().title() or "Phrases", r["phrase_id"], r["ibani"].strip(), r["english"].strip(), r.get("audio_id", "")))
    for r in rows("lexicon/lexicon.csv"):
        if verified(r):
            pos = (r.get("pos") or "").strip().lower()
            items.append((f"Words: {pos}" if pos else "Words", r["entry_id"], r["ibani"].strip(), r["english"].strip(), ""))

    items = [i for i in items if i[2] and i[3]]
    if not items:
        print("No verified rows in ibani-library yet. content.json left unchanged (sample content stays).")
        return 0

    AUDIO_OUT.mkdir(parents=True, exist_ok=True)
    groups = OrderedDict()
    for unit, wid, ib, en, aid in items:
        audio = f"/audio/{wid}.mp3"
        if aid in clips:
            src = LIB / "audio" / "clips" / clips[aid]["file_path"].replace("\\", "/").split("clips/")[-1]
            if src.exists():
                ext = src.suffix or ".mp3"
                shutil.copy(src, AUDIO_OUT / f"{wid}{ext}")
                audio = f"/audio/{wid}{ext}"
        groups.setdefault(unit, []).append({"id": wid, "ibani": ib, "english": en, "audio": audio, "sample": False})

    units = []
    for n, (title, words) in enumerate(groups.items(), 1):
        lessons = []
        for k in range(0, len(words), PER_LESSON):
            chunk = words[k:k + PER_LESSON]
            lessons.append({"id": f"l1u{n}le{k // PER_LESSON + 1}", "title": f"Lesson {k // PER_LESSON + 1}", "words": chunk})
        units.append({"id": f"l1u{n}", "title": title, "lessons": lessons})

    content = json.loads(CONTENT.read_text(encoding="utf-8"))
    for lv in content["levels"]:
        if lv["id"] == "l1":
            lv["units"] = units
        else:
            lv["units"] = []
            lv["comingSoon"] = True
    content.setdefault("meta", {})["sample"] = False
    CONTENT.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total = sum(len(g) for g in groups.values())
    print(f"Built {len(units)} units, {total} verified words, {sum(1 for g in groups.values() for w in g if w['audio'].split('.')[-1] in ('mp3','wav','m4a','ogg') and (AUDIO_OUT / Path(w['audio']).name).exists())} with audio.")
    return 0


sys.exit(main())
