"""Export training pairs for embedding fine-tuning.

Reads the processed MedCall dataset and exports three files:
  - pairs_train.jsonl   — (anchor, positive) pairs for metric learning
  - pairs_val.jsonl     — validation set (10% of train split)
  - hard_negatives.jsonl — triplets (anchor, positive, hard_negative) by branch

Each line: {"anchor": "<complaint_tr>", "positive": "<evidence_text>", "label": 1}
Triplet line: {"anchor": ..., "positive": ..., "negative": ...}

Usage:
    python training/prepare_training_data.py [--data-dir data] [--out-dir training/data]
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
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
    parser = argparse.ArgumentParser(description="Prepare embedding fine-tuning data")
    parser.add_argument("--data-dir", default=str(REPO_ROOT / "data"), help="Path to data/")
    parser.add_argument("--out-dir", default=str(REPO_ROOT / "training" / "data"), help="Output directory")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    random.seed(args.seed)

    # Load all processed splits
    all_examples: list[dict] = []
    for split_name in ("train", "val", "test"):
        split_path = data_dir / "processed" / f"{split_name}.jsonl"
        if split_path.exists():
            rows = _load_jsonl(split_path)
            for r in rows:
                r["_split"] = split_name
            all_examples.extend(rows)
            print(f"Loaded {len(rows)} {split_name} examples")

    if not all_examples:
        print("ERROR: No processed examples found. Run 'medcall generate' first.", file=sys.stderr)
        sys.exit(1)

    # --- Build (anchor, positive) pairs ---
    # anchor = complaint_tr (patient natural language)
    # positive = evidence_text (medical text the complaint maps to)
    train_pairs: list[dict] = []
    val_pairs: list[dict] = []
    by_branch: dict[str, list[dict]] = defaultdict(list)

    for ex in all_examples:
        anchor = str(ex.get("complaint_tr") or ex.get("normalized_complaint_tr") or "").strip()
        positive = str(ex.get("evidence_text") or ex.get("text") or "").strip()
        branch = str(ex.get("branch") or "").strip()
        medical_term = str(ex.get("medical_term_tr") or "").strip()

        if not anchor or not positive:
            continue

        pair = {
            "anchor": anchor,
            "positive": positive,
            "medical_term": medical_term,
            "branch": branch,
            "label": 1,
        }

        split = ex.get("_split", "train")
        if split == "train":
            train_pairs.append(pair)
            by_branch[branch].append(pair)
        else:
            val_pairs.append(pair)

    # --- Build hard-negative triplets ---
    # For each train pair, find a negative from a DIFFERENT branch
    triplets: list[dict] = []
    branch_pools = {br: [p["positive"] for p in pairs] for br, pairs in by_branch.items()}
    all_branches = list(branch_pools.keys())

    for pair in train_pairs:
        anchor_branch = pair["branch"]
        other_branches = [b for b in all_branches if b != anchor_branch and branch_pools[b]]
        if not other_branches:
            continue
        neg_branch = random.choice(other_branches)
        negative = random.choice(branch_pools[neg_branch])
        triplets.append({
            "anchor": pair["anchor"],
            "positive": pair["positive"],
            "negative": negative,
        })

    # --- Write outputs ---
    def write_jsonl(path: Path, rows: list[dict]) -> None:
        with path.open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"Wrote {len(rows)} records to {path}")

    write_jsonl(out_dir / "pairs_train.jsonl", train_pairs)
    write_jsonl(out_dir / "pairs_val.jsonl", val_pairs)
    write_jsonl(out_dir / "hard_negatives.jsonl", triplets)

    # Summary
    print(f"\nSummary:")
    print(f"  Train pairs:      {len(train_pairs)}")
    print(f"  Val pairs:        {len(val_pairs)}")
    print(f"  Hard negatives:   {len(triplets)}")
    print(f"  Branches covered: {len(by_branch)}")
    for br, pairs in sorted(by_branch.items(), key=lambda x: -len(x[1])):
        print(f"    {br}: {len(pairs)} pairs")


if __name__ == "__main__":
    main()
