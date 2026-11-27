"""Build 100%-fresh OR-v6 canonical manifests (7,160 total records = 7,000 fresh + 160 derived).

Zero records are reused from any prior revision (b168265 / 5c23163 / 71b49b0):
  - All 6 external baselines were upgraded/added to full published-paper rigor:
      BoTorch-qLogNEHVI, MORBO-c, hetGP-cParEGO, SAASBO-cMOO, Tan-GPR-KG-Fixed,
      and the newly added OR nearest-neighbor SK-MOO-MOCBA (Rojas-Gonzalez et al. 2020 EJOR).
  - S-HetMOO and its ablations received 3 pure-logic fixes (subspace freeze on rescreen=False,
    objective-tie deduplication in terminal/finalist sets, homoscedastic guard).
  - HD-Spectral-30 / HD-Spectral-30-Permuted reference_front() was tightened via wide DCT +
    14-round exact coordinate-ascent Pareto polishing.

Exact record decomposition (zero reused items):
  - wave1_eng_and_abl:
      * ED-Staff-24 (10 methods x 3 budgets x 20 seeds [6001..6020], n_oos=1000)      =   600 fresh
      * Microgrid-BESS-24 (10 methods x 3 budgets x 20 seeds [7001..7020], n_oos=1000)=   600 fresh
      * ED-Staff-24 gamma sweep (4 thresholds x 20 seeds [6001..6020], n_oos=1000)    =    80 fresh
      * Ablation & Sensitivity (16 non-derived x 20 seeds [4000..4019])               =   320 fresh
      * Ablation & Sensitivity exact-alias derived rows (8 x 20)                      =   160 derived
      -> Wave 1 subtotal: 1,600 fresh + 160 derived = 1,760 records
  - wave2_synth_n300_n500:
      * 10 synthetic problems x 9 methods x 2 budgets {300, 500} x 20 seeds [4000..4019] = 3,600 fresh
  - wave3_synth_n800:
      * 10 synthetic problems x 9 methods x 1 budget {800} x 20 seeds [4000..4019]       = 1,800 fresh
  - Grand Total: 7,000 fresh runs (3,720,000 planned optimization evals) + 160 derived
               = 7,160 total reconciled records (358 distinct 20-seed cells; 359 display rows).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
WAVES = ("wave1_eng_and_abl", "wave2_synth_n300_n500", "wave3_synth_n800")

NEW_METHOD = "SK-MOO-MOCBA"
# Empirical per-method relative wall-clock cost weights for LPT-balanced shard packing
METHOD_WEIGHTS: Dict[str, float] = {
    "S-HetMOO": 1.2,
    "Pooled-S-MOO": 1.0,
    "GaussPlugin-S-HetMOO": 1.2,
    "R1-ZeroRep-S-HetMOO": 1.8,
    "SK-MOO-MOCBA": 2.2,
    "Tan-GPR-KG-Fixed": 2.5,
    "MORBO-c": 4.5,
    "hetGP-cParEGO": 7.0,
    "BoTorch-qLogNEHVI": 8.0,
    "SAASBO-cMOO": 18.0,
}
BUDGET_MULT = {300: 0.35, 500: 1.0, 800: 3.5}


def _est_weight(item: dict) -> float:
    b = int(item["budget"])
    bm = BUDGET_MULT.get(b, b / 500.0)
    tt = item["task_type"]
    if tt in ("phase4", "ed24", "microgrid24"):
        mw = METHOD_WEIGHTS.get(item["method"], 2.0)
        # Scale up slightly for d=50 or DES OOS evaluation
        extra = 1.35 if item.get("problem") == "HD-Sparse-50" else (1.15 if tt == "ed24" else 1.0)
        return round(mw * bm * extra, 3)
    return round(1.2 * bm, 3)


def _add_sk_items_for_wave(wave: str, base_items: List[dict]) -> List[dict]:
    """Clone exact (problem/task_type, budget, seed, n_oos) tuples from S-HetMOO for SK-MOO-MOCBA."""
    added: List[dict] = []
    seen = set()
    for it in base_items:
        if it.get("method") != "S-HetMOO":
            continue
        tt = it["task_type"]
        if tt == "phase4":
            key = f"phase4|{it['problem']}|{it['budget']}|{NEW_METHOD}|{it['seed']}"
            if key in seen:
                continue
            seen.add(key)
            new_it = {
                "task_type": "phase4",
                "item_key": key,
                "problem": it["problem"],
                "budget": int(it["budget"]),
                "method": NEW_METHOD,
                "seed": int(it["seed"]),
            }
        elif tt in ("ed24", "microgrid24"):
            key = f"{tt}|{it['budget']}|{NEW_METHOD}|{it['seed']}"
            if key in seen:
                continue
            seen.add(key)
            new_it = {
                "task_type": tt,
                "item_key": key,
                "budget": int(it["budget"]),
                "method": NEW_METHOD,
                "seed": int(it["seed"]),
                "n_oos": int(it["n_oos"]),
            }
        else:
            continue
        new_it["weight"] = _est_weight(new_it)
        added.append(new_it)
    return added


def build_wave(source: Path, shuffle_seed: int) -> dict:
    old = json.loads(source.read_text(encoding="utf-8"))
    wave = old["wave"]

    # Collect EVERY existing non-derived item from canonical or_v3 manifest (items + reused_items)
    base_items: List[dict] = []
    for original in old["items"] + old.get("reused_items", []):
        it = {
            k: v
            for k, v in original.items()
            if k not in ("idx", "source_manifest_idx", "source_wave")
        }
        it["weight"] = _est_weight(it)
        base_items.append(it)

    # Add exact paired SK-MOO-MOCBA items
    sk_items = _add_sk_items_for_wave(wave, base_items)
    fresh = base_items + sk_items

    # Sort descending by estimated weight (LPT) with deterministic tie-breaking shuffle
    # so heavy SAASBO/BoTorch/hetGP N=800 runs are isolated into dedicated small shards
    # rather than mixing with 10-second S-HetMOO runs!
    rng = np.random.default_rng(shuffle_seed)
    tie_noise = rng.uniform(0.0, 1e-6, size=len(fresh))
    order = sorted(range(len(fresh)), key=lambda i: (-fresh[i]["weight"], fresh[i]["item_key"], tie_noise[i]))
    fresh = [fresh[i] for i in order]

    derived = [
        {
            k: v
            for k, v in item.items()
            if k not in ("idx", "source_manifest_idx", "source_wave")
        }
        for item in old.get("derived_items", [])
    ]

    entries = fresh + derived
    if len({it["item_key"] for it in entries}) != len(entries):
        raise ValueError(f"Duplicate item_key in {wave}")
    for idx, item in enumerate(entries):
        item["idx"] = idx

    return {
        "wave": wave,
        "revision": "or_v6_20261126",
        "source_manifest": f"cluster/manifests/or_v3_20261123/{source.name}",
        "total_items": len(fresh),
        "total_records": len(entries),
        "items": fresh,
        "reused_items": [],
        "derived_items": derived,
    }


def build_all(source_dir: Path):
    seeds = {
        "wave1_eng_and_abl": 202661,
        "wave2_synth_n300_n500": 202662,
        "wave3_synth_n800": 202663,
    }
    manifests = {wave: build_wave(source_dir / f"{wave}.json", seeds[wave]) for wave in WAVES}
    groups = {
        name: [it for data in manifests.values() for it in data[name]]
        for name in ("items", "reused_items", "derived_items")
    }
    counts = {name: len(items) for name, items in groups.items()}
    if counts != {"items": 7000, "reused_items": 0, "derived_items": 160}:
        raise ValueError(f"Unexpected OR-v6 cohort counts: {counts}")
    if len({it["item_key"] for items in groups.values() for it in items}) != 7160:
        raise ValueError("Cross-wave identity collision")
    fresh_evals = sum(it["budget"] for it in groups["items"])
    if fresh_evals != 3720000:
        raise ValueError(f"Unexpected OR-v6 fresh optimization budget: {fresh_evals}")
    return manifests, {
        "revision": "or_v6_20261126",
        "record_count": 7160,
        "distinct_20seed_cells": 358,
        "display_table_rows_note": "359 display rows = 358 distinct 20-seed cells + 1 cross-table reuse (ED-Staff-24 N=500 gamma=0.72)",
        "fresh_count": 7000,
        "reused_count": 0,
        "derived_count": 160,
        "fresh_optimization_evals": fresh_evals,
        "reused_optimization_evals": 0,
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
    parser.add_argument("--source-dir", type=Path, default=ROOT / "cluster/manifests/or_v3_20261123")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "manifests")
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
