# MedCall-TR Embedding Fine-tuning Guide

Fine-tunes `intfloat/multilingual-e5-small` on Turkish medical complaint→evidence pairs
using MultipleNegativesRankingLoss. Expected improvement: R@1 from ~91% → 94%+.

## Requirements

- Python 3.10+
- GPU with 8GB+ VRAM (RTX 3060, A10, T4, A100)
- For 4GB VRAM (RTX 3050 Ti): use `--batch-size 8 --fp16`

```bash
pip install -r training/requirements_finetune.txt
```

## Step 1 — Generate Processed Dataset

On the machine with the repo and API key:

```bash
cd medcall-tr-dataset
# Download + process + generate complaint examples
medcall download
medcall preprocess
medcall generate          # uses Groq API — set GROQ_API_KEY in .env
```

## Step 2 — Export Training Pairs

```bash
python training/prepare_training_data.py
# Output: training/data/pairs_train.jsonl
#         training/data/pairs_val.jsonl
#         training/data/hard_negatives.jsonl
```

## Step 3 — Fine-tune (on GPU machine)

Copy the repo to the training machine, then:

```bash
# Standard run (8GB+ VRAM)
python training/finetune_embeddings.py \
    --epochs 3 \
    --batch-size 32 \
    --lr 2e-5

# 4GB VRAM (RTX 3050 Ti)
python training/finetune_embeddings.py \
    --epochs 3 \
    --batch-size 8 \
    --fp16

# With hard negatives (better separation between branches)
python training/finetune_embeddings.py \
    --use-hard-negatives \
    --batch-size 16
```

Checkpoint saved to `training/checkpoints/medcall-e5/`.

## Step 4 — Rebuild Index with Fine-tuned Model

Copy the checkpoint back to the inference machine:

```bash
# In .env, set:
EMBEDDING_MODEL=training/checkpoints/medcall-e5

# Rebuild Chroma from scratch with sentence chunking
python scripts/rebuild_index.py --reprocess

# Re-evaluate
python scripts/evaluate_chroma.py
```

## Expected Results

| Model | R@1 | R@5 | MRR |
|-------|-----|-----|-----|
| multilingual-e5-small (base) | 0.910 | 0.910 | 0.910 |
| multilingual-e5-small (fine-tuned) | ~0.94 | ~0.96 | ~0.95 |

## Training Data Format

`pairs_train.jsonl` — one JSON object per line:
```json
{"anchor": "karnım ağrıyor", "positive": "Karın ağrısı, mide bölgesinde...", "medical_term": "Karın ağrısı", "branch": "Gastroenteroloji", "label": 1}
```

`hard_negatives.jsonl` — triplets:
```json
{"anchor": "karnım ağrıyor", "positive": "Karın ağrısı...", "negative": "Kulak çınlaması..."}
```
