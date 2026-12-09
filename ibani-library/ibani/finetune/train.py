"""LoRA fine-tuning on the Ibani chat data. Run on a GPU (Kaggle/Colab).

    pip install transformers peft accelerate
    python -m ibani.finetune.data --out model_data
    python -m ibani.finetune.train --data model_data --out ibani-lora

Uses a plain transformers Trainer, and loss is computed on the assistant's
answer only (see data.build_example).
"""

import argparse
import json
from pathlib import Path

from .data import build_example, read_jsonl

DEFAULT_BASE = "Qwen/Qwen2.5-1.5B-Instruct"


def encode_all(tokenizer, rows, max_len):
    out, skipped = [], 0
    for r in rows:
        ex = build_example(tokenizer, r["messages"], max_len)
        if ex is None:
            skipped += 1
        else:
            out.append(ex)
    return out, skipped


class Collator:
    def __init__(self, pad_id):
        self.pad_id = pad_id

    def __call__(self, batch):
        import torch
        n = max(len(b["input_ids"]) for b in batch)
        pad = lambda seq, v: seq + [v] * (n - len(seq))
        return {
            "input_ids": torch.tensor([pad(b["input_ids"], self.pad_id) for b in batch]),
            "labels": torch.tensor([pad(b["labels"], -100) for b in batch]),
            "attention_mask": torch.tensor([pad(b["attention_mask"], 0) for b in batch]),
        }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="model_data")
    ap.add_argument("--out", default="ibani-lora")
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--epochs", type=float, default=3)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--max-len", type=int, default=256)
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--bf16", action="store_true", help="use on A100/H100; Kaggle T4 needs the default fp16")
    ap.add_argument("--seed", type=int, default=13)
    a = ap.parse_args(argv)

    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments

    tok = AutoTokenizer.from_pretrained(a.base)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    train, sk1 = encode_all(tok, read_jsonl(Path(a.data) / "train.jsonl"), a.max_len)
    valid, sk2 = encode_all(tok, read_jsonl(Path(a.data) / "valid.jsonl"), a.max_len)
    print(f"train {len(train)} (skipped {sk1}), valid {len(valid)} (skipped {sk2})")
    if not train:
        raise SystemExit("no training examples survived tokenisation; check --max-len and the chat template")

    dtype = torch.bfloat16 if a.bf16 else torch.float16
    model = AutoModelForCausalLM.from_pretrained(a.base, torch_dtype=dtype)
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(
        r=a.rank, lora_alpha=2 * a.rank, lora_dropout=0.05, task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    # fp16 training needs the trainable LoRA weights in fp32
    for p in model.parameters():
        if p.requires_grad:
            p.data = p.data.float()
    model.print_trainable_parameters()

    args = TrainingArguments(
        output_dir=a.out, num_train_epochs=a.epochs, learning_rate=a.lr,
        per_device_train_batch_size=a.batch, per_device_eval_batch_size=a.batch,
        gradient_accumulation_steps=a.grad_accum, lr_scheduler_type="cosine", warmup_ratio=0.05,
        fp16=not a.bf16, bf16=a.bf16, logging_steps=20, eval_strategy="epoch", save_strategy="epoch",
        save_total_limit=2, load_best_model_at_end=True, metric_for_best_model="eval_loss",
        greater_is_better=False, report_to="none", seed=a.seed, remove_unused_columns=False)
    trainer = Trainer(model=model, args=args, train_dataset=train, eval_dataset=valid,
                      data_collator=Collator(tok.pad_token_id))
    trainer.train()
    model.save_pretrained(a.out)
    tok.save_pretrained(a.out)
    Path(a.out, "ibani_run.json").write_text(json.dumps(
        {"base": a.base, "epochs": a.epochs, "lr": a.lr, "rank": a.rank, "max_len": a.max_len,
         "train_examples": len(train)}, indent=2), encoding="utf-8")
    print("saved adapter to", a.out)


if __name__ == "__main__":
    main()
