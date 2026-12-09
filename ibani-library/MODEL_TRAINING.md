# Training the Ibani model

This fine-tunes a small open model with LoRA on the dictionary data. It was **not trained or run in the sandbox this kit was written in** (no GPU, no ML packages), so the training and evaluation scripts are untested end to end. The data preparation, loss masking, metrics and the lookup assistant are tested (`python3 -m unittest discover -s tests`). Expect to fix small environment issues on first run.

## What the model will and won't do

Trained on this library alone it learns **single words and short phrases**: Ibani → English, English → Ibani, plain-keyboard spellings, and saying "I don't have that word" for words it doesn't know. It will **not** write fluent Ibani sentences or hold a conversation, because the data contains no sentences. Do not use it to translate whole sentences. To go further you need running text you have the rights to use (see "Adding sentences").

## Run on Kaggle (free GPU)

1. New notebook → Settings → Accelerator **GPU T4 x2** (one is used) → Internet **On**.
2. Upload the `ibani-library` folder as a dataset, or `git clone` it if you've pushed it.
3. In a notebook cell:

```bash
%cd /kaggle/working/ibani-library      # adjust to where the folder is
!pip install -q transformers peft accelerate
!python -m ibani.finetune.data --out model_data
!python -m ibani.finetune.train --data model_data --out ibani-lora
!python -m ibani.finetune.evaluate --adapter ibani-lora --out eval_report.json
```

Training 5,000 short examples for 3 epochs on a 1.5B model should take roughly 10 to 30 minutes on a T4 (my estimate, not measured). On an A100 or H100 add `--bf16`. If you run out of memory, lower `--batch` and raise `--grad-accum`.

Qwen2.5-1.5B-Instruct is the default base (`--base`). It was not chosen because it knows Ibani, which it almost certainly doesn't; it is small, has a chat template and fits a T4. Check its licence for your use, and try another base if you prefer.

## Reading the evaluation

`evaluate.py` scores the tuned model and the untuned base on words **held out from training**:

| Check | Meaning |
|---|---|
| `ibani_to_english` | Answer contains a correct English gloss for an unseen word. A **low score here is expected**: a model cannot guess the meaning of a word it never saw. This tests whether it learned the format, not Ibani. |
| `english_to_ibani` | Answer lists at least one correct Ibani word, for glosses whose words were all unseen. Same caveat. |
| `unknown_word` | On invented, altered words, how often it says it doesn't have them. Higher is better. |
| `false_refusal` | How often it wrongly refuses a real test word. Lower is better. |

Because the split is by word, the held-out score measures generalisation, which a vocabulary-only dataset can barely support. The numbers that matter for a word-lookup model are memorisation of the **training** words: ask the model about words from `data/pairs/train.jsonl` yourself and compare with the dictionary. For exact lookup, the dictionary-grounded assistant (`python -m ibani.assistant`) is more reliable than any fine-tuned model of this size.

## Adding sentences

Build chat-format examples (one JSON per line, with a `messages` list ending in an `assistant` turn) and pass them in:

```bash
python -m ibani.finetune.data --out model_data --extra-jsonl my_sentences.jsonl
```

Only add text you own or have permission to use. The Ibani New Testament that the TTS repo points to is the largest parallel text I found, but it is copyrighted and I did not include it.
