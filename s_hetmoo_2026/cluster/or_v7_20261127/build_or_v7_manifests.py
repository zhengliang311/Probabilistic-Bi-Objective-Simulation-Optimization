"""Build bounded OR-v7 canonical manifests (7,160 total = 1,920 fresh OR-v7 + 5,080 retained OR-v6 + 160 derived).

Exact Stage-3 scope isolation:
  OR-v7 fixes two confirmed Stage-3 logic defects in s_hetmoo/optimizer.py (C1: fixed-support
  surrogate synchronization before Stage-3 return-to-exploration; C2: global tol=1e-8
  objective-tie deduplication across Layer-1, Layer-2 backfill, and low-score fallback in
  _select_finalists). Stage 2, surrogate.py, acquisition.py, R1-ZeroRep-S-HetMOO (n_stage3=0),
  NoRep-NoOCBA (n_stage3=0), and all 6 external comparators are untouched and bit-for-bit invariant.

Exact record decomposition:
  - wave1_eng_and_abl:
      * Fresh OR-v7 (720 runs): ED-Staff-24 (S-HetMOO, Pooled-S-MOO, GaussPlugin-S-HetMOO = 180)
                                + Microgrid-BESS-24 (same 3 methods = 180)
                                + ED-Staff-24 gamma sweep (4 x 20 = 80)
                                + Ablation/sensitivity with Stage 3 active (14 x 20 = 280)
      * Retained OR-v6 (880 runs): 6 external + R1-ZeroRep on ED (420) & MG (420) + NoRep-NoOCBA (40)
      * Re-derived from fresh OR-v7 (160 records): 8 exact-alias ablation rows x 20 seeds
  - wave2_synth_n300_n500:
      * Fresh OR-v7 (800 runs): 10 problems x {S-HetMOO, Pooled-S-MOO} x {300, 500} x 20 seeds
      * Retained OR-v6 (2,800 runs): 10 problems x {R1-ZeroRep + 6 external} x {300, 500} x 20 seeds
  - wave3_synth_n800:
      * Fresh OR-v7 (400 runs): 10 problems x {S-HetMOO, Pooled-S-MOO} x {800} x 20 seeds
      * Retained OR-v6 (1,400 runs): 10 problems x {R1-ZeroRep + 6 external} x {800} x 20 seeds
  - Grand Total: 1,920 fresh OR-v7 (1,012,000 opt evals) + 5,080 retained OR-v6 (2,708,000 opt evals)
                 + 160 derived = 7,160 reconciled records (358 distinct 20-seed cells; 359 display rows).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
WAVES = ("wave1_eng_and_abl", "wave2_synth_n300_n500", "wave3_synth_n800")

STAGE3_METHODS = {"S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO"}


def is_stage3_affected(item: dict) -> bool:
    """Return True iff item executes Stage 3 (n_stage3 > 0) in s_hetmoo/optimizer.py."""
    tt = item["task_type"]
    if tt in ("phase4", "ed24", "microgrid24"):
        return item.get("method") in STAGE3_METHODS
    if tt == "ed24_gamma":
        return True
    if tt == "ablation":
        return item.get("variant") != "NoRep-NoOCBA"
    raise ValueError(f"Unknown task_type: {tt}")


def build_wave(source: Path, shuffle_seed: int) -> dict:
    old = json.loads(source.read_text(encoding="utf-8"))
    wave = old["wave"]

    fresh: List[dict] = []
    reused: List[dict] = []
    for original in old["items"] + old.get("reused_items", []):
        it = {
            k: v
            for k, v in original.items()
            if k not in ("idx", "source_manifest_idx", "source_wave")
        }
        if is_stage3_affected(it):
            fresh.append(it)
        else:
            it["retained_from"] = "or_v6_20261126"
            reused.append(it)

    # LPT ordering on fresh items (descending weight) with deterministic tie-breaking
    rng = np.random.default_rng(shuffle_seed)
    tie_noise = rng.uniform(0.0, 1e-6, size=len(fresh))
    order = sorted(
        range(len(fresh)),
        key=lambda i: (-float(fresh[i].get("weight", 1.0)), fresh[i]["item_key"], tie_noise[i]),
    )
    fresh = [fresh[i] for i in order]
    reused.sort(key=lambda it: it["item_key"])

    derived = [
        {
            k: v
            for k, v in item.items()
            if k not in ("idx", "source_manifest_idx", "source_wave")
        }
        for item in old.get("derived_items", [])
    ]

    entries = fresh + reused + derived
    if len({it["item_key"] for it in entries}) != len(entries):
        raise ValueError(f"Duplicate item_key in {wave}")
    for idx, item in enumerate(entries):
        item["idx"] = idx

    return {
        "wave": wave,
        "revision": "or_v7_20261127",
        "source_manifest": f"cluster/or_v6_20261126/manifests/{source.name}",
        "total_items": len(fresh),
        "total_reused": len(reused),
        "total_derived": len(derived),
        "total_records": len(entries),
        "items": fresh,
        "reused_items": reused,
        "derived_items": derived,
    }


def build_all(source_dir: Path):
    seeds = {
        "wave1_eng_and_abl": 202671,
        "wave2_synth_n300_n500": 202672,
        "wave3_synth_n800": 202673,
    }
    manifests = {wave: build_wave(source_dir / f"{wave}.json", seeds[wave]) for wave in WAVES}
    groups = {
        name: [it for data in manifests.values() for it in data[name]]
        for name in ("items", "reused_items", "derived_items")
    }
    counts = {name: len(items) for name, items in groups.items()}
    if counts != {"items": 1920, "reused_items": 5080, "derived_items": 160}:
        raise ValueError(f"Unexpected OR-v7 cohort counts: {counts}")
    if len({it["item_key"] for items in groups.values() for it in items}) != 7160:
        raise ValueError("Cross-wave identity collision")

    # Verify EVERY derived source key belongs to fresh OR-v7 items (since all derived aliases come from S-HetMOO / Pooled-S-MOO)
    fresh_keys = {it["item_key"] for it in groups["items"]}
    for d_it in groups["derived_items"]:
        if d_it["source_item_key"] not in fresh_keys:
            raise ValueError(f"Derived alias source not in fresh OR-v7 items: {d_it['source_item_key']}")

    fresh_evals = sum(int(it["budget"]) for it in groups["items"])
    reused_evals = sum(int(it["budget"]) for it in groups["reused_items"])
    if fresh_evals != 1012000 or reused_evals != 2708000:
        raise ValueError(f"Unexpected OR-v7 optimization budgets: fresh={fresh_evals}, reused={reused_evals}")

    return manifests, {
        "revision": "or_v7_20261127",
        "record_count": 7160,
        "distinct_20seed_cells": 358,
        "display_table_rows_note": "359 display rows = 358 distinct 20-seed cells + 1 cross-table reuse (ED-Staff-24 N=500 gamma=0.72)",
        "fresh_count": 1920,
        "reused_count": 5080,
        "derived_count": 160,
        "fresh_optimization_evals": fresh_evals,
        "reused_optimization_evals": reused_evals,
        "canonical_total_optimization_evals": fresh_evals + reused_evals,
        "derived_rows_add_simulation_cost": 0,
        "waves": {
            wave: {
                "fresh": len(data["items"]),
                "reused": len(data["reused_items"]),
                "derived": len(data["derived_items"]),
            }
            for wave, data in manifests.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=ROOT / "cluster/or_v6_20261126/manifests",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "manifests",
    )
    args = parser.parse_args()
    manifests, summary = build_all(args.source_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for wave, data in manifests.items():
        (args.out_dir / f"{wave}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    (args.out_dir / "SCOPE_SUMMARY.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
