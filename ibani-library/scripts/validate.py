#!/usr/bin/env python3
"""Validate the Ibani Library CSVs. Usage: python3 scripts/validate.py"""
import csv
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATUS = {"draft", "needs_review", "verified", "rejected"}
PERMISSION = {"not_requested", "requested", "granted", "denied", "to_verify"}

# file -> (columns, required, id column, enums)
SCHEMAS = {
    "data/sources.csv": (
        ["source_id", "title", "type", "year", "holder", "url", "permission_status", "notes"],
        ["source_id", "title", "type", "permission_status"],
        "source_id",
        {"permission_status": PERMISSION},
    ),
    "data/lexicon/lexicon.csv": (
        ["entry_id", "ibani", "tone_marked", "pos", "english", "example_ibani",
         "example_english", "dialect", "source_id", "status", "verified_by", "notes"],
        ["entry_id", "ibani", "english", "source_id", "status"],
        "entry_id",
        {"status": STATUS},
    ),
    "data/phrases/phrases.csv": (
        ["phrase_id", "category", "ibani", "english", "audio_id", "dialect",
         "source_id", "status", "verified_by", "notes"],
        ["phrase_id", "category", "ibani", "english", "source_id", "status"],
        "phrase_id",
        {"status": STATUS},
    ),
    "data/parallel/parallel.csv": (
        ["pair_id", "ibani", "english", "split", "source_id", "status", "verified_by", "notes"],
        ["pair_id", "ibani", "english", "source_id", "status"],
        "pair_id",
        {"status": STATUS, "split": {"", "train", "dev", "test"}},
    ),
    "data/audio/audio_index.csv": (
        ["audio_id", "file_path", "transcript_ibani", "speaker_id", "speaker_gender",
         "speaker_age_band", "village", "dialect", "consent_id", "duration_sec",
         "source_id", "status", "verified_by"],
        ["audio_id", "file_path", "speaker_id", "consent_id", "source_id", "status"],
        "audio_id",
        {"status": STATUS},
    ),
    "data/consent/consents.csv": (
        ["consent_id", "speaker_id", "date", "scope", "signed_form_ref", "withdrawn"],
        ["consent_id", "speaker_id", "date", "scope"],
        "consent_id",
        {"withdrawn": {"", "yes", "no"}},
    ),
}

errors, warnings = [], []


def load(rel):
    path = ROOT / rel
    if not path.exists():
        errors.append(f"{rel}: file missing")
        return None
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)


def main():
    tables = {}
    for rel, (cols, required, idcol, enums) in SCHEMAS.items():
        loaded = load(rel)
        if loaded is None:
            continue
        header, rows = loaded
        if header != cols:
            errors.append(f"{rel}: header mismatch.\n    expected: {cols}\n    found:    {header}")
            continue
        seen = set()
        for n, row in enumerate(rows, start=2):  # line 1 is header
            where = f"{rel}:{n}"
            for col in required:
                if not (row[col] or "").strip():
                    errors.append(f"{where}: '{col}' is required")
            rid = row[idcol]
            if rid in seen:
                errors.append(f"{where}: duplicate {idcol} '{rid}'")
            seen.add(rid)
            for col, allowed in enums.items():
                if row[col] not in allowed:
                    errors.append(f"{where}: '{col}' = '{row[col]}' not in {sorted(allowed)}")
            if "status" in row and row["status"] == "verified" and not row.get("verified_by", "").strip():
                errors.append(f"{where}: status is 'verified' but 'verified_by' is empty")
            for col in ("ibani", "transcript_ibani", "example_ibani"):
                val = row.get(col) or ""
                if val and unicodedata.normalize("NFC", val) != val:
                    warnings.append(f"{where}: '{col}' is not NFC-normalised")
        tables[rel] = rows

    # Cross-file checks
    sources = {r["source_id"]: r for r in tables.get("data/sources.csv", [])}
    consents = {r["consent_id"]: r for r in tables.get("data/consent/consents.csv", [])}
    audio = {r["audio_id"]: r for r in tables.get("data/audio/audio_index.csv", [])}

    for rel in ("data/lexicon/lexicon.csv", "data/phrases/phrases.csv",
                "data/parallel/parallel.csv", "data/audio/audio_index.csv"):
        for n, row in enumerate(tables.get(rel, []), start=2):
            sid = row["source_id"]
            if sid and sid not in sources:
                errors.append(f"{rel}:{n}: unknown source_id '{sid}'")
            elif sid and sources[sid]["permission_status"] not in ("granted",):
                errors.append(f"{rel}:{n}: source '{sid}' permission_status is "
                              f"'{sources[sid]['permission_status']}', not 'granted'")

    for n, row in enumerate(tables.get("data/audio/audio_index.csv", []), start=2):
        cid = row["consent_id"]
        if cid and cid not in consents:
            errors.append(f"data/audio/audio_index.csv:{n}: unknown consent_id '{cid}'")
        elif cid and consents[cid]["withdrawn"] == "yes":
            errors.append(f"data/audio/audio_index.csv:{n}: consent '{cid}' was withdrawn")
        if row["file_path"] and not (ROOT / row["file_path"]).exists():
            errors.append(f"data/audio/audio_index.csv:{n}: file not found '{row['file_path']}'")

    for n, row in enumerate(tables.get("data/phrases/phrases.csv", []), start=2):
        aid = row["audio_id"]
        if aid and aid not in audio:
            errors.append(f"data/phrases/phrases.csv:{n}: unknown audio_id '{aid}'")

    # Duplicate text warnings
    for rel, col in (("data/parallel/parallel.csv", "ibani"), ("data/lexicon/lexicon.csv", "ibani")):
        seen = {}
        for n, row in enumerate(tables.get(rel, []), start=2):
            key = (row[col] or "").strip().lower()
            if key and key in seen:
                warnings.append(f"{rel}:{n}: same '{col}' text as line {seen[key]}")
            seen.setdefault(key, n)

    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    counts = ", ".join(f"{Path(k).stem}={len(v)}" for k, v in tables.items())
    print(f"\nRows: {counts}")
    print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
