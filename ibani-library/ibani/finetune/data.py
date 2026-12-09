"""Prepare chat-format fine-tuning data (standard library only).

    python -m ibani.finetune.data --out model_data

Reads data/instructions/{train,valid}.jsonl, adds
  * "not in my dictionary" examples built from altered words, so the model learns
    to say it doesn't know a word instead of inventing a meaning;
  * plain-keyboard examples (user types without tones or dots);
  * optional extra examples from --extra-jsonl (same chat format), e.g. sentence
    pairs you have the rights to use.
The test split is never touched here; evaluate.py uses it.
"""

import argparse
import json
import random
import unicodedata as ud
from pathlib import Path

from ..build import TEMPLATES_WORD, pick
from ..text import search_key
from .metrics import listed_ibani_words

ROOT = Path(__file__).resolve().parents[2]
REFUSAL = "I don't have “{w}” in my Ibani dictionary, so I can't tell you what it means."
SUBSTITUTES = "bdfghjklmnprstwyz"


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def fake_words(headwords, known_keys, n, seed):
    """Alter real headwords by swapping 1-2 plain consonants/vowels, keeping every
    tone mark and dot-below letter, so fakes look like real Ibani spelling. A fake is
    kept only if its search_key is not in `known_keys` (every real word we know of)."""
    rng = random.Random(seed)
    pool = sorted({h for h in headwords if " " not in h and len(h) >= 4})
    out, seen, tries = [], set(), 0
    while len(out) < n and tries < n * 200:
        tries += 1
        word = list(ud.normalize("NFC", rng.choice(pool)))
        spots = [i for i, c in enumerate(word) if c in "abdefghijklmnoprstuwyz"]
        if not spots:
            continue
        for i in rng.sample(spots, min(len(spots), rng.choice((1, 2)))):
            word[i] = rng.choice([c for c in SUBSTITUTES + "aeiou" if c != word[i]])
        fake = "".join(word)
        key = search_key(fake)
        if key in known_keys or key in seen:
            continue
        seen.add(key)
        out.append(fake)
    return out


def refusal_example(word, idx):
    return {"id": f"neg-{idx:05d}", "task": "unknown_word", "messages": [
        {"role": "user", "content": pick(TEMPLATES_WORD, word).format(w=word)},
        {"role": "assistant", "content": REFUSAL.format(w=word)}]}


def plain_keyboard_examples(pairs, rng, fraction):
    """User types a word without tones/dots; the answer shows the proper spelling."""
    out = []
    for p in pairs:
        head = p["ibani"]
        plain = search_key(head)
        if plain == head.casefold() or " " in head or rng.random() > fraction:
            continue
        senses = " | ".join(p["english"].split(" | "))
        out.append({"id": f"plain-{p['id']}", "task": "plain_keyboard", "messages": [
            {"role": "user", "content": pick(TEMPLATES_WORD, plain).format(w=plain)},
            {"role": "assistant", "content": f"“{plain}” is usually written “{head}”: {senses}."}]})
    return out


def build_example(tokenizer, messages, max_len):
    """Tokenise one chat and mask everything except the final assistant turn.

    Returns {"input_ids", "labels", "attention_mask"} or None if the prompt/answer
    can't be separated cleanly or the example is longer than max_len.
    """
    prompt = tokenizer.apply_chat_template(messages[:-1], add_generation_prompt=True, tokenize=True)
    full = tokenizer.apply_chat_template(messages, tokenize=True)
    prompt, full = list(prompt), list(full)
    if full[: len(prompt)] != prompt or len(full) <= len(prompt) or len(full) > max_len:
        return None
    labels = [-100] * len(prompt) + full[len(prompt):]
    return {"input_ids": full, "labels": labels, "attention_mask": [1] * len(full)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--library", default=str(ROOT), help="path to the ibani-library folder")
    ap.add_argument("--out", default="model_data")
    ap.add_argument("--negatives", type=int, default=300, help="unknown-word refusal examples for train")
    ap.add_argument("--plain-fraction", type=float, default=0.2)
    ap.add_argument("--extra-jsonl", help="extra chat-format training examples (messages list per line)")
    ap.add_argument("--seed", type=int, default=13)
    a = ap.parse_args(argv)
    lib = Path(a.library)
    rng = random.Random(a.seed)

    lexicon = read_jsonl(lib / "data" / "lexicon.jsonl")
    known = {e["search_key"] for e in lexicon}
    known |= {e["search_key"] for e in read_jsonl(lib / "data" / "review" / "json_only.jsonl")}
    headwords = [e["headword"] for e in lexicon if e["quality"] == "ok"]

    train = read_jsonl(lib / "data" / "instructions" / "train.jsonl")
    valid = read_jsonl(lib / "data" / "instructions" / "valid.jsonl")
    train_pairs = read_jsonl(lib / "data" / "pairs" / "train.jsonl")

    # English->Ibani answers list several words; drop any train example that names a
    # held-out test word, otherwise the model sees test words before evaluation.
    test_keys = {search_key(p["ibani"]) for p in read_jsonl(lib / "data" / "pairs" / "test.jsonl")}
    before = len(train)
    train = [r for r in train if r["task"] != "english_to_ibani" or not any(
        search_key(w) in test_keys for w in listed_ibani_words(r["messages"][-1]["content"]))]
    print(f"dropped {before - len(train)} train examples that mention test words")

    # Fakes for train and valid come from different seeds and must not overlap.
    fakes = fake_words(headwords, known, a.negatives + 40, a.seed)
    train_fakes, valid_fakes = fakes[: a.negatives], fakes[a.negatives:]
    train += [refusal_example(w, i) for i, w in enumerate(train_fakes)]
    valid += [refusal_example(w, 10000 + i) for i, w in enumerate(valid_fakes)]
    train += plain_keyboard_examples(train_pairs, rng, a.plain_fraction)
    if a.extra_jsonl:
        extra = read_jsonl(a.extra_jsonl)
        bad = [i for i, r in enumerate(extra) if not r.get("messages") or r["messages"][-1].get("role") != "assistant"]
        if bad:
            raise SystemExit(f"--extra-jsonl rows {bad[:5]} lack a final assistant message")
        train += extra

    rng.shuffle(train)
    write_jsonl(Path(a.out) / "train.jsonl", train)
    write_jsonl(Path(a.out) / "valid.jsonl", valid)
    from collections import Counter
    print("train:", len(train), dict(Counter(r.get("task", "extra") for r in train)))
    print("valid:", len(valid), dict(Counter(r.get("task", "extra") for r in valid)))


if __name__ == "__main__":
    main()
