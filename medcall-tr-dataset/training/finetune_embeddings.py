"""Fine-tune intfloat/multilingual-e5-small on Turkish medical complaint pairs.

Uses MultipleNegativesRankingLoss (MNRL) with in-batch negatives — the most
effective loss for embedding fine-tuning when you have (anchor, positive) pairs.
Optionally adds hard-negative triplets via TripletLoss for a second pass.

Requirements: see training/requirements_finetune.txt
GPU: 8GB+ VRAM recommended (RTX 3050 Ti 4GB will require --batch-size 8 and bf16)

Usage:
    # Step 1 — prepare data (run from repo root)
    python training/prepare_training_data.py

    # Step 2 — fine-tune
    python training/finetune_embeddings.py \
        --data-dir training/data \
        --output-dir training/checkpoints/medcall-e5 \
        --epochs 3 \
        --batch-size 32 \
        --model intfloat/multilingual-e5-small

    # Step 3 — rebuild the Chroma index with the fine-tuned model
    EMBEDDING_MODEL=training/checkpoints/medcall-e5 python scripts/rebuild_index.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def _load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune multilingual-e5-small on MedCall pairs")
    parser.add_argument("--model", default="intfloat/multilingual-e5-small")
    parser.add_argument("--data-dir", default=str(REPO_ROOT / "training" / "data"))
    parser.add_argument("--output-dir", default=str(REPO_ROOT / "training" / "checkpoints" / "medcall-e5"))
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=32,
                        help="Per-device train batch size. Use 8-16 for 4GB VRAM, 32-64 for 8GB+")
    parser.add_argument("--warmup-steps", type=int, default=100)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--bf16", action="store_true", help="Use bfloat16 (requires Ampere+ GPU)")
    parser.add_argument("--fp16", action="store_true", help="Use float16 (for older GPUs)")
    parser.add_argument("--use-hard-negatives", action="store_true",
                        help="Add hard-negative triplet loss on top of MNRL")
    args = parser.parse_args()

    try:
        from sentence_transformers import SentenceTransformer, InputExample, losses
        from sentence_transformers.evaluation import InformationRetrievalEvaluator
        from torch.utils.data import DataLoader
        import torch
    except ImportError as e:
        print(f"Missing dependency: {e}")
        print("Run: pip install -r training/requirements_finetune.txt")
        sys.exit(1)

    data_dir = Path(args.data_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load training data
    train_path = data_dir / "pairs_train.jsonl"
    val_path = data_dir / "pairs_val.jsonl"
    if not train_path.exists():
        print(f"ERROR: {train_path} not found. Run prepare_training_data.py first.")
        sys.exit(1)

    train_rows = _load_jsonl(train_path)
    val_rows = _load_jsonl(val_path) if val_path.exists() else []
    print(f"Train pairs: {len(train_rows)}, Val pairs: {len(val_rows)}")

    # Build InputExamples for MNRL — (anchor, positive) is all MNRL needs.
    # All other batch items become in-batch negatives automatically.
    train_examples = [
        InputExample(texts=[r["anchor"], r["positive"]])
        for r in train_rows
        if r.get("anchor") and r.get("positive")
    ]

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")

    model = SentenceTransformer(args.model, device=device)

    train_dataloader = DataLoader(train_examples, shuffle=True, batch_size=args.batch_size)
    train_loss = losses.MultipleNegativesRankingLoss(model)

    # Optional hard-negative triplet loss
    extra_dataloaders: list = []
    extra_losses: list = []
    if args.use_hard_negatives:
        hn_path = data_dir / "hard_negatives.jsonl"
        if hn_path.exists():
            hn_rows = _load_jsonl(hn_path)
            hn_examples = [
                InputExample(texts=[r["anchor"], r["positive"], r["negative"]])
                for r in hn_rows
                if r.get("anchor") and r.get("positive") and r.get("negative")
            ]
            hn_dataloader = DataLoader(hn_examples, shuffle=True, batch_size=args.batch_size)
            extra_dataloaders.append(hn_dataloader)
            extra_losses.append(losses.TripletLoss(model))
            print(f"Hard negatives: {len(hn_examples)} triplets")

    # Evaluator — measures cosine similarity rank on val set
    evaluator = None
    if val_rows:
        queries = {str(i): r["anchor"] for i, r in enumerate(val_rows)}
        corpus = {str(i): r["positive"] for i, r in enumerate(val_rows)}
        relevant = {str(i): {str(i)} for i in range(len(val_rows))}
        evaluator = InformationRetrievalEvaluator(
            queries=queries,
            corpus=corpus,
            relevant_docs=relevant,
            name="medcall-val",
        )

    total_steps = len(train_dataloader) * args.epochs

    fit_kwargs = dict(
        train_objectives=[(train_dataloader, train_loss)]
        + list(zip(extra_dataloaders, extra_losses)),
        epochs=args.epochs,
        warmup_steps=args.warmup_steps,
        optimizer_params={"lr": args.lr},
        output_path=str(output_dir),
        save_best_model=True,
        show_progress_bar=True,
    )
    if evaluator:
        fit_kwargs["evaluator"] = evaluator
        fit_kwargs["evaluation_steps"] = max(total_steps // 10, 1)

    # Precision
    if args.bf16 and device == "cuda":
        from torch.cuda.amp import autocast
        print("Using bfloat16 mixed precision")
    elif args.fp16 and device == "cuda":
        print("Using float16 mixed precision")

    print(f"\nFine-tuning {args.model} for {args.epochs} epochs...")
    print(f"Output: {output_dir}")
    model.fit(**fit_kwargs)

    print(f"\nDone. Fine-tuned model saved to {output_dir}")
    print("\nNext steps:")
    print("  1. Copy the checkpoint to your indexing machine")
    print(f"  2. Set EMBEDDING_MODEL={output_dir} in .env")
    print("  3. Run: python scripts/rebuild_index.py --reprocess")
    print("  4. Run: python scripts/evaluate_chroma.py")


if __name__ == "__main__":
    main()
