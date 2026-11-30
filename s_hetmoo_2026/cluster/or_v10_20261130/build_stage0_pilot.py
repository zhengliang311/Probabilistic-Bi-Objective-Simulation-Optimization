"""Build OR-v10 Stage-0 5-Seed Stress-Gate Pilot manifest (90 runs across 8 problems).

Uses the exact first 5 canonical seeds (4000..4004 synthetic, 6001..6005 ED-Staff-24,
7001..7005 Microgrid-BESS-24) so Stage-0 pilot metrics are directly comparable to 8b40d06
and all 6 external baselines.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST_DIR = HERE / "manifests"
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

SYNTH_PROBLEMS = [
    "Homo-Null-20",
    "HD-Sparse-20",
    "HD-Sparse-50",
    "HD-Nonlin-20",
    "HD-Skewed-20",
    "HD-Spectral-30",
]
SYNTH_BUDGETS = [500, 800]
SYNTH_SEEDS = list(range(4000, 4005))

ENG_BUDGETS = [300, 500, 800]
ED_SEEDS = list(range(6001, 6006))
MG_SEEDS = list(range(7001, 7006))


def main() -> None:
    items = []
    for b in SYNTH_BUDGETS:
        w = 3.0 if b == 800 else 1.5
        for p in SYNTH_PROBLEMS:
            for s in SYNTH_SEEDS:
                items.append(
                    {
                        "task_type": "phase4",
                        "problem": p,
                        "budget": b,
                        "method": "S-HetMOO",
                        "seed": s,
                        "weight": w,
                        "item_key": f"phase4|{p}|N{b}|S-HetMOO|s{s}",
                    }
                )
    for b in ENG_BUDGETS:
        w = 4.0 if b == 800 else (2.5 if b == 500 else 1.5)
        for s in ED_SEEDS:
            items.append(
                {
                    "task_type": "ed24",
                    "problem": "ED-Staff-24",
                    "budget": b,
                    "method": "S-HetMOO",
                    "seed": s,
                    "n_oos": 1000,
                    "weight": w,
                    "item_key": f"ed24|ED-Staff-24|N{b}|S-HetMOO|s{s}",
                }
            )
        for s in MG_SEEDS:
            items.append(
                {
                    "task_type": "microgrid24",
                    "problem": "Microgrid-BESS-24",
                    "budget": b,
                    "method": "S-HetMOO",
                    "seed": s,
                    "n_oos": 1000,
                    "weight": w,
                    "item_key": f"microgrid24|Microgrid-BESS-24|N{b}|S-HetMOO|s{s}",
                }
            )

    # Sort descending by weight for LPT load balancing across shards
    items.sort(key=lambda it: (-float(it["weight"]), it["item_key"]))
    for idx, it in enumerate(items):
        it["idx"] = idx

    manifest = {
        "wave": "stage0_pilot",
        "revision": "or_v10_20261130_stage0",
        "total_items": len(items),
        "items": items,
    }
    out_path = MANIFEST_DIR / "stage0_pilot.json"
    out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"manifest": str(out_path), "total_items": len(items)}))


if __name__ == "__main__":
    main()
