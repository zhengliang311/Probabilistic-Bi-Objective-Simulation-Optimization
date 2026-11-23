"""Merge per-problem Phase 4 Slurm shard JSONL files into one unified summary CSV + Wilcoxon-Holm report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from experiments.run_phase4_main import summarize_jsonl


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=str, default="experiments/results_phase4_full")
    args = parser.parse_args()

    root = Path(args.root)
    merged = root / "phase4_runs_merged.jsonl"
    seen = set()
    n_rows = 0
    with open(merged, "w", encoding="utf-8") as out_f:
        for jp in sorted(root.rglob("phase4_runs.jsonl")):
            if jp.resolve() == merged.resolve():
                continue
            with open(jp, encoding="utf-8") as in_f:
                for line in in_f:
                    line = line.strip()
                    if not line:
                        continue
                    rec = json.loads(line)
                    key = (rec["problem"], int(rec["budget"]), rec["method"], int(rec["seed"]))
                    if key not in seen:
                        seen.add(key)
                        out_f.write(json.dumps(rec) + "\n")
                        n_rows += 1
    print(f"Merged {n_rows} unique Phase 4 runs into {merged}")
    if n_rows > 0:
        summarize_jsonl(merged, root)


if __name__ == "__main__":
    main()
