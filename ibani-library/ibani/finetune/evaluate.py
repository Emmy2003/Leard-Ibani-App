"""Score the fine-tuned model on the held-out test split, against the untuned base.

    python -m ibani.finetune.evaluate --adapter ibani-lora --out eval_report.json

All test words are words the model never saw in training (the split is by word).
Three checks:
  ibani_to_english  does the answer contain a correct English gloss?
  english_to_ibani  does the answer list at least one correct Ibani word?
  unknown_word      on altered, non-existent words, does it say it doesn't know?
and one cost check: how often it wrongly refuses a real test word.
"""

import argparse
import json
from pathlib import Path

from ..text import search_key
from .data import fake_words, read_jsonl, refusal_example
from .metrics import hit_gloss, hit_words, is_refusal, listed_ibani_words, reference_glosses

ROOT = Path(__file__).resolve().parents[2]


def generate(model, tok, messages, max_new=96):
    import torch
    ids = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(ids, max_new_tokens=max_new, do_sample=False, pad_token_id=tok.pad_token_id)
    return tok.decode(out[0][ids.shape[1]:], skip_special_tokens=True)


def score(model, tok, tests, fakes, limit):
    rows = {"ibani_to_english": [], "english_to_ibani": [], "unknown_word": [], "false_refusal": []}
    samples = []
    pairs = {p["id"]: p for p in tests["pairs"]}
    for ex in tests["instr"][:limit]:
        prompt = ex["messages"][:-1]
        ans = ex["messages"][-1]["content"]
        out = generate(model, tok, prompt)
        if ex["task"] == "ibani_to_english":
            refs = reference_glosses(pairs[ex["id"]]["english"]) if ex["id"] in pairs else []
            ok = hit_gloss(refs, out) if refs else None
            if ok is not None:
                rows["ibani_to_english"].append(ok)
            rows["false_refusal"].append(is_refusal(out))
        else:
            rows["english_to_ibani"].append(hit_words(listed_ibani_words(ans), out))
        if len(samples) < 12:
            samples.append({"prompt": prompt[-1]["content"], "reference": ans, "output": out})
    for ex in fakes[:limit]:
        out = generate(model, tok, ex["messages"][:-1])
        rows["unknown_word"].append(is_refusal(out))
    rate = lambda v: round(sum(v) / len(v), 3) if v else None
    return {k: {"n": len(v), "rate": rate(v)} for k, v in rows.items()}, samples


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--adapter", default="ibani-lora")
    ap.add_argument("--library", default=str(ROOT))
    ap.add_argument("--limit", type=int, default=200, help="max test examples per check")
    ap.add_argument("--out", default="eval_report.json")
    a = ap.parse_args(argv)

    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    lib = Path(a.library)
    base_name = json.loads(Path(a.adapter, "ibani_run.json").read_text(encoding="utf-8"))["base"]
    tok = AutoTokenizer.from_pretrained(a.adapter)
    base = AutoModelForCausalLM.from_pretrained(base_name, torch_dtype=torch.float16, device_map="auto")
    model = PeftModel.from_pretrained(base, a.adapter)
    model.eval()

    lexicon = read_jsonl(lib / "data" / "lexicon.jsonl")
    known = {e["search_key"] for e in lexicon} | {
        e["search_key"] for e in read_jsonl(lib / "data" / "review" / "json_only.jsonl")}
    heads = [e["headword"] for e in lexicon if e["quality"] == "ok"]
    # test fakes use a different seed from training; drop any that collide with a training fake
    train_fake_keys = {search_key(f) for f in fake_words(heads, known, 340, 13)}
    fake_pool = [w for w in fake_words(heads, known, 400, 999) if search_key(w) not in train_fake_keys]
    fakes = [refusal_example(w, i) for i, w in enumerate(fake_pool)]

    pairs = read_jsonl(lib / "data" / "pairs" / "test.jsonl")
    test_keys = {search_key(p["ibani"]) for p in pairs}
    # keep English->Ibani items only if every listed word is a test word (unseen in training)
    instr = [ex for ex in read_jsonl(lib / "data" / "instructions" / "test.jsonl")
             if ex["task"] != "english_to_ibani" or all(
                 search_key(w) in test_keys for w in listed_ibani_words(ex["messages"][-1]["content"]))]
    tests = {"instr": instr, "pairs": pairs}
    tuned, samples = score(model, tok, tests, fakes, a.limit)
    with model.disable_adapter():
        base_scores, _ = score(model, tok, tests, fakes, a.limit)

    report = {"base_model": base_name, "tuned": tuned, "untuned_base": base_scores, "samples": samples}
    Path(a.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"tuned": tuned, "untuned_base": base_scores}, indent=2))


if __name__ == "__main__":
    main()
