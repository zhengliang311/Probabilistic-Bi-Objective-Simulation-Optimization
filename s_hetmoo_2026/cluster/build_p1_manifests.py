"""
Build canonical deterministic manifests for ultra-high-parallel sharded execution
via `scheduleurm submit-cpu-batch` across Linux HPC compute nodes (node001..node007, gpu1, gpu2).

Every single item carries a unique canonical `item_key` and an estimated compute weight
for Longest-Processing-Time (LPT) intra-shard scheduling. Items within each wave are
deterministically interleaved across methods/budgets (fixed seed 2026) so every shard
[start, end) receives an identical balanced workload with zero stragglers.

Waves (100% homogeneous Linux cluster, 20 macro-replications everywhere):
  - wave1_eng_and_abl.json     : 1,520 items
      * Microgrid-BESS-24 (Real CAISO 2024 CSV, 1000-day disjoint OOS CRN): 3 budgets x 8 methods x 20 seeds = 480
      * ED-Staff-24 (1000-day CRN): 3 budgets x 8 methods x 20 seeds = 480
      * ED-Staff-24 gamma_term frontier (N=500): 4 gammas x 20 seeds = 80
      * Table 3 Ablations & Sensitivity (N=500, exact seeds 4000..4019): 24 configs x 20 seeds = 480
  - wave2_synth_n300_n500.json : 3,200 items
      * ALL 10 synthetic benchmarks x N in {300, 500} x 8 methods (incl. SAASBO-cMOO) x 20 seeds = 3,200
  - wave3_synth_n800.json      : 1,600 items
      * ALL 10 synthetic benchmarks x N = 800 x 8 methods (incl. SAASBO-cMOO) x 20 seeds = 1,600
Total: 6,320 paired runs (100% uniform hardware & Python 3.11 runtime!).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from experiments.run_ablations_sensitivity import ABLATION_CONFIGS, SENSITIVITY_CONFIGS
from experiments.run_phase4_main import DEFAULT_PROBLEMS as P4_PROBLEMS


ROOT = Path(__file__).resolve().parent.parent
MANIFEST_DIR = ROOT / "cluster" / "manifests"

ENG_METHODS_8 = [
    "S-HetMOO",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "hetGP-cParEGO",
    "MORBO-c",
    "Pooled-S-MOO",
    "GaussPlugin-S-HetMOO",
    "Tan-GPR-KG-Fixed",
]

P4_METHODS_8 = [
    "S-HetMOO",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "Tan-GPR-KG-Fixed",
    "Pooled-S-MOO",
    "R1-ZeroRep-S-HetMOO",
]

ABLATION_PLAN = [
    ("HD-Nonlin-20", ["Full S-HetMOO (v2.3)", "NoHet (Pooled-S-MOO)", "NoRep-NoOCBA"]),
    ("HD-Skewed-20", ["Full S-HetMOO (v2.3)", "NoHet (Pooled-S-MOO)", "NoTailCal (GaussPlugin)", "NoRep-NoOCBA"]),
    ("HD-Spectral-30", ["Full S-HetMOO (v2.3)", "NoHet (Pooled-S-MOO)", "NoSpectralPrior (Box)"]),
]


def _est_weight(method: str, budget: int) -> float:
    base = {
        "BoTorch-qLogNEHVI": 6.0,
        "SAASBO-cMOO": 5.0,
        "hetGP-cParEGO": 2.0,
        "MORBO-c": 1.8,
        "R1-ZeroRep-S-HetMOO": 2.2,
        "S-HetMOO": 1.2,
        "Pooled-S-MOO": 1.0,
        "GaussPlugin-S-HetMOO": 1.2,
        "Tan-GPR-KG-Fixed": 1.0,
    }.get(method, 1.2)
    b_scale = {300: 0.35, 500: 1.0, 800: 3.5}.get(int(budget), 1.0)
    return round(base * b_scale, 3)


def _save_manifest(wave_name: str, items: List[Dict[str, Any]], seed: int) -> Path:
    # Deterministic shuffle so every contiguous [start, end) shard gets identical fast/heavy mix
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(items)).tolist()
    shuffled = [items[i] for i in order]
    # Verify strict item_key uniqueness
    keys = [it["item_key"] for it in shuffled]
    assert len(keys) == len(set(keys)), f"Duplicate item_keys detected in {wave_name}!"

    for idx, it in enumerate(shuffled):
        it["idx"] = idx

    payload = {
        "wave": wave_name,
        "total_items": len(shuffled),
        "shuffle_seed": seed,
        "items": shuffled,
    }
    out_path = MANIFEST_DIR / f"{wave_name}.json"
    raw = json.dumps(payload, indent=None, separators=(",", ":"))
    out_path.write_text(raw, encoding="utf-8")
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    print(f"  [Manifest] {out_path.name}: {len(shuffled):4d} unique items | sha256={digest}")
    return out_path


def main() -> None:
    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

    # ---- Wave 1: Engineering (Microgrid Real CAISO 2024 + ED-Staff-24 + gamma) + Table 3 Ablations ----
    w1: List[Dict[str, Any]] = []
    # 1a. Microgrid-BESS-24 (Real CAISO 2024 CSV, 1000-day disjoint OOS CRN)
    for b in [300, 500, 800]:
        for m in ENG_METHODS_8:
            for s in range(7001, 7021):
                w1.append({
                    "task_type": "microgrid24",
                    "item_key": f"microgrid24|{b}|{m}|{s}",
                    "budget": b,
                    "method": m,
                    "seed": s,
                    "n_oos": 1000,
                    "weight": _est_weight(m, b),
                })
    # 1b. ED-Staff-24 (1000-day CRN)
    for b in [300, 500, 800]:
        for m in ENG_METHODS_8:
            for s in range(6001, 6021):
                w1.append({
                    "task_type": "ed24",
                    "item_key": f"ed24|{b}|{m}|{s}",
                    "budget": b,
                    "method": m,
                    "seed": s,
                    "n_oos": 1000,
                    "weight": _est_weight(m, b),
                })
    # 1c. ED-Staff-24 gamma_term risk frontier (N=500, 20 seeds)
    for g in [0.45, 0.55, 0.65, 0.82]:
        for s in range(6001, 6021):
            w1.append({
                "task_type": "ed24_gamma",
                "item_key": f"ed24_gamma|500|{g:.2f}|{s}",
                "gamma": g,
                "budget": 500,
                "seed": s,
                "n_oos": 1000,
                "weight": _est_weight("S-HetMOO", 500),
            })
    # 1d. Table 3 Ablations & Hyperparameter Sensitivity (N=500, exact seeds 4000..4019)
    for prob_name in ("HD-Sparse-50", "HD-Nonlin-20"):
        for vname, ov in SENSITIVITY_CONFIGS.items():
            for s in range(4000, 4020):
                w1.append({
                    "task_type": "ablation",
                    "item_key": f"ablation|sensitivity|{prob_name}|{vname}|500|{s}",
                    "suite": "sensitivity",
                    "problem": prob_name,
                    "variant": vname,
                    "budget": 500,
                    "seed": s,
                    "overrides": ov,
                    "weight": _est_weight("S-HetMOO", 500),
                })
    for prob_name, vlist in ABLATION_PLAN:
        for vname in vlist:
            ov = ABLATION_CONFIGS[vname]
            for s in range(4000, 4020):
                w1.append({
                    "task_type": "ablation",
                    "item_key": f"ablation|ablation|{prob_name}|{vname}|500|{s}",
                    "suite": "ablation",
                    "problem": prob_name,
                    "variant": vname,
                    "budget": 500,
                    "seed": s,
                    "overrides": ov,
                    "weight": _est_weight("S-HetMOO", 500),
                })
    _save_manifest("wave1_eng_and_abl", w1, seed=202601)

    # ---- Wave 2: All 10 Synthetic Benchmarks @ N in {300, 500} x 8 methods x 20 seeds ----
    w2: List[Dict[str, Any]] = []
    for b in [300, 500]:
        for p in P4_PROBLEMS:
            for m in P4_METHODS_8:
                for s in range(4000, 4020):
                    w2.append({
                        "task_type": "phase4",
                        "item_key": f"phase4|{p}|{b}|{m}|{s}",
                        "problem": p,
                        "budget": b,
                        "method": m,
                        "seed": s,
                        "weight": _est_weight(m, b),
                    })
    _save_manifest("wave2_synth_n300_n500", w2, seed=202602)

    # ---- Wave 3: All 10 Synthetic Benchmarks @ N = 800 x 8 methods x 20 seeds ----
    w3: List[Dict[str, Any]] = []
    for p in P4_PROBLEMS:
        for m in P4_METHODS_8:
            for s in range(4000, 4020):
                w3.append({
                    "task_type": "phase4",
                    "item_key": f"phase4|{p}|800|{m}|{s}",
                    "problem": p,
                    "budget": 800,
                    "method": m,
                    "seed": s,
                    "weight": _est_weight(m, 800),
                })
    _save_manifest("wave3_synth_n800", w3, seed=202603)

    print(f"Total cluster workload across all 3 waves: {len(w1) + len(w2) + len(w3):,} items.")


if __name__ == "__main__":
    main()
