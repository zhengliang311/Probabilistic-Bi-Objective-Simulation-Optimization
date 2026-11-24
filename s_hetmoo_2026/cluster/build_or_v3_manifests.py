"""
Build deterministic ultra-high-parallel manifests for OR-v3 (2026-11-23):
  1. Stage-3 Gate Verification (`gate_v3_pilot.json`):
     5-seed paired cluster gate across ED-Staff-24, Microgrid-BESS-24, Het-RZDT2,
     HD-Sparse-50, HD-Skewed-20, HD-Nonlin-20, and Homo-Null-20 (distinct pilot seeds 8001..8005).
  2. Stage-4 Formal 20-Seed Campaign (`wave1_eng_and_abl.json`, `wave2_synth_n300_n500.json`, `wave3_synth_n800.json`):
     - Reuses ONLY the 5 completely untouched external baselines (`BoTorch-qLogNEHVI`,
       `SAASBO-cMOO`, `MORBO-c`, `hetGP-cParEGO`, `Tan-GPR-KG-Fixed`) on the 10 unchanged
       synthetic problems (`phase4`) and unchanged `Microgrid-BESS-24` (`microgrid24`)
       from verified commit `5c231638d135ad767a02f4d4b12e49f1dfcdd106`.
     - Executes 100% FRESH across `node001..node007`:
         * ALL 9 methods (including `R1-ZeroRep-S-HetMOO`) on recalibrated `ED-Staff-24` (540 runs)
         * `ED-Staff-24` gamma frontier at N=500 (80 runs)
         * `S-HetMOO`, `Pooled-S-MOO`, `GaussPlugin-S-HetMOO`, `R1-ZeroRep-S-HetMOO` on `Microgrid-BESS-24` (240 runs)
         * `S-HetMOO`, `Pooled-S-MOO`, `R1-ZeroRep-S-HetMOO` on all 10 synthetic benchmarks x 3 budgets (1,800 runs)
         * All 16 distinct sensitivity/ablation variants x 20 seeds (320 fresh + 160 exact cross-table derived = 480 runs)
     Total formal 20-seed dataset: 6,440 verified records (2,980 fresh + 3,300 verified 5c23163 external baselines + 160 derived).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from experiments.run_ablations_sensitivity import ABLATION_CONFIGS, SENSITIVITY_CONFIGS
from experiments.run_phase4_main import DEFAULT_PROBLEMS as P4_PROBLEMS


ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "cluster" / "manifests" / "or_v3_20261123"
BASELINE_COMMIT = "5c231638d135ad767a02f4d4b12e49f1dfcdd106"

UNTOUCHED_EXTERNAL_BASELINES = {
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "Tan-GPR-KG-Fixed",
}

ENG_METHODS_9 = [
    "S-HetMOO",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "hetGP-cParEGO",
    "MORBO-c",
    "Pooled-S-MOO",
    "GaussPlugin-S-HetMOO",
    "R1-ZeroRep-S-HetMOO",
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

EQUIVALENT_DERIVED = {
    "Default (r0=3, 19/69/12, g=0.72)": "S-HetMOO",
    "Full S-HetMOO (v2.3)": "S-HetMOO",
    "NoHet (Pooled-S-MOO)": "Pooled-S-MOO",
}


def _est_weight(method: str, budget: int) -> float:
    base = {
        "BoTorch-qLogNEHVI": 6.0,
        "SAASBO-cMOO": 5.0,
        "hetGP-cParEGO": 2.0,
        "MORBO-c": 1.8,
        "R1-ZeroRep-S-HetMOO": 1.8,
        "S-HetMOO": 1.2,
        "Pooled-S-MOO": 1.0,
        "GaussPlugin-S-HetMOO": 1.2,
        "Tan-GPR-KG-Fixed": 1.0,
    }.get(method, 1.2)
    b_scale = {300: 0.35, 500: 1.0, 800: 3.5}.get(int(budget), 1.0)
    return round(base * b_scale, 3)


def _assert_untouched_files_since_5c23163() -> None:
    """Verify via git that synthetic benchmarks & microgrid simulator are byte-identical to 5c23163."""
    repo_root = ROOT.parent
    for rel in [
        "s_hetmoo_2026/benchmarks/synthetic_suite.py",
        "s_hetmoo_2026/engineering_cases/microgrid_bess_24.py",
        "s_hetmoo_2026/phase0_tan_errata/problems.py",
    ]:
        r = subprocess.run(
            ["git", "diff", "--quiet", BASELINE_COMMIT, "--", rel],
            cwd=repo_root,
            capture_output=True,
            text=True,
        )
        if r.returncode != 0:
            raise RuntimeError(f"Cannot reuse 5c23163 external baselines: {rel} differs from {BASELINE_COMMIT}!")


def _write_wave(
    wave_name: str,
    fresh_items: List[Dict[str, Any]],
    reused_items: List[Dict[str, Any]],
    derived_items: List[Dict[str, Any]],
    seed: int,
) -> Path:
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(fresh_items)).tolist()
    shuffled = [dict(fresh_items[i]) for i in order]
    reused_cp = [dict(x) for x in reused_items]
    derived_cp = [dict(x) for x in derived_items]

    all_entries = shuffled + reused_cp + derived_cp
    keys = [it["item_key"] for it in all_entries]
    assert len(keys) == len(set(keys)), f"Duplicate item_key in {wave_name}"

    for idx, it in enumerate(all_entries):
        it["idx"] = idx

    payload = {
        "wave": wave_name,
        "revision": "or_v3_20261123",
        "baseline_commit": BASELINE_COMMIT,
        "total_items": len(shuffled),
        "total_records": len(all_entries),
        "shuffle_seed": seed,
        "items": shuffled,
        "reused_items": reused_cp,
        "derived_items": derived_cp,
    }
    out_path = OUT_DIR / f"{wave_name}.json"
    raw = json.dumps(payload, indent=None, separators=(",", ":"))
    out_path.write_text(raw, encoding="utf-8")
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
    print(
        f"  [Manifest] {out_path.name:28s}: fresh={len(shuffled):4d} | reused={len(reused_cp):4d} "
        f"| derived={len(derived_cp):3d} | total={len(all_entries):4d} | sha256={digest}"
    )
    return out_path


def build_gate_manifest() -> None:
    gate_items: List[Dict[str, Any]] = []
    gate_seeds = [8001, 8002, 8003, 8004, 8005]

    # Gate A1: ED-Staff-24 at N = 500 across key comparators
    for m in ["S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO", "R1-ZeroRep-S-HetMOO", "BoTorch-qLogNEHVI", "hetGP-cParEGO", "Tan-GPR-KG-Fixed"]:
        for s in gate_seeds:
            gate_items.append({
                "task_type": "ed24",
                "item_key": f"ed24|500|{m}|{s}",
                "budget": 500,
                "method": m,
                "seed": s,
                "n_oos": 1000,
                "weight": _est_weight(m, 500),
            })

    # Gate A2: Microgrid-BESS-24 at N in {500, 800}
    for b in [500, 800]:
        for m in ["S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO", "R1-ZeroRep-S-HetMOO", "hetGP-cParEGO", "Tan-GPR-KG-Fixed"]:
            for s in gate_seeds:
                gate_items.append({
                    "task_type": "microgrid24",
                    "item_key": f"microgrid24|{b}|{m}|{s}",
                    "budget": b,
                    "method": m,
                    "seed": s,
                    "n_oos": 1000,
                    "weight": _est_weight(m, b),
                })

    # Gate B: Key Synthetic Diagnostic Benchmarks
    syn_gate = [
        ("Het-RZDT2", [300, 500, 800], ["S-HetMOO", "R1-ZeroRep-S-HetMOO", "Pooled-S-MOO", "Tan-GPR-KG-Fixed"]),
        ("HD-Sparse-50", [300, 500, 800], ["S-HetMOO", "R1-ZeroRep-S-HetMOO", "Pooled-S-MOO", "hetGP-cParEGO"]),
        ("HD-Skewed-20", [500], ["S-HetMOO", "R1-ZeroRep-S-HetMOO", "Pooled-S-MOO", "hetGP-cParEGO"]),
        ("HD-Nonlin-20", [500], ["S-HetMOO", "R1-ZeroRep-S-HetMOO", "Pooled-S-MOO", "hetGP-cParEGO"]),
        ("Homo-Null-20", [500], ["S-HetMOO", "Pooled-S-MOO", "R1-ZeroRep-S-HetMOO"]),
    ]
    for prob, budgets, methods in syn_gate:
        for b in budgets:
            for m in methods:
                for s in gate_seeds:
                    gate_items.append({
                        "task_type": "phase4",
                        "item_key": f"phase4|{prob}|{b}|{m}|{s}",
                        "problem": prob,
                        "budget": b,
                        "method": m,
                        "seed": s,
                        "weight": _est_weight(m, b),
                    })

    _write_wave("gate_v3_pilot", gate_items, [], [], seed=20261123)


def build_formal_manifests() -> None:
    _assert_untouched_files_since_5c23163()

    # ---- Wave 1: Engineering + Gamma + Ablations ----
    w1_fresh: List[Dict[str, Any]] = []
    w1_reused: List[Dict[str, Any]] = []
    w1_derived: List[Dict[str, Any]] = []

    # 1a. Microgrid-BESS-24 (9 methods x 3 budgets x 20 seeds = 540: 240 fresh + 300 verified 5c23163 external baselines)
    for b in [300, 500, 800]:
        for m in ENG_METHODS_9:
            for s in range(7001, 7021):
                entry = {
                    "task_type": "microgrid24",
                    "item_key": f"microgrid24|{b}|{m}|{s}",
                    "budget": b,
                    "method": m,
                    "seed": s,
                    "n_oos": 1000,
                    "weight": _est_weight(m, b),
                }
                if m in UNTOUCHED_EXTERNAL_BASELINES:
                    w1_reused.append(entry)
                else:
                    w1_fresh.append(entry)

    # 1b. ED-Staff-24 (ALL 9 methods x 3 budgets x 20 seeds = 540 FRESH on recalibrated {4..14}^24)
    for b in [300, 500, 800]:
        for m in ENG_METHODS_9:
            for s in range(6001, 6021):
                w1_fresh.append({
                    "task_type": "ed24",
                    "item_key": f"ed24|{b}|{m}|{s}",
                    "budget": b,
                    "method": m,
                    "seed": s,
                    "n_oos": 1000,
                    "weight": _est_weight(m, b),
                })

    # 1c. ED-Staff-24 gamma_term frontier (4 gammas x 20 seeds = 80 FRESH)
    for g in [0.45, 0.55, 0.65, 0.82]:
        for s in range(6001, 6021):
            w1_fresh.append({
                "task_type": "ed24_gamma",
                "item_key": f"ed24_gamma|500|{g:.2f}|{s}",
                "gamma": g,
                "budget": 500,
                "seed": s,
                "n_oos": 1000,
                "weight": _est_weight("S-HetMOO", 500),
            })

    # 1d. Sensitivity & Ablation (480 records: 320 fresh + 160 exact cross-table derived)
    for prob_name in ("HD-Sparse-50", "HD-Nonlin-20"):
        for vname, ov in SENSITIVITY_CONFIGS.items():
            for s in range(4000, 4020):
                entry = {
                    "task_type": "ablation",
                    "item_key": f"ablation|sensitivity|{prob_name}|{vname}|500|{s}",
                    "suite": "sensitivity",
                    "problem": prob_name,
                    "variant": vname,
                    "budget": 500,
                    "seed": s,
                    "overrides": ov,
                    "weight": _est_weight("S-HetMOO", 500),
                }
                if vname in EQUIVALENT_DERIVED:
                    eq_m = EQUIVALENT_DERIVED[vname]
                    entry["source_item_key"] = f"phase4|{prob_name}|500|{eq_m}|{s}"
                    w1_derived.append(entry)
                else:
                    w1_fresh.append(entry)

    for prob_name, vlist in ABLATION_PLAN:
        for vname in vlist:
            ov = ABLATION_CONFIGS[vname]
            for s in range(4000, 4020):
                entry = {
                    "task_type": "ablation",
                    "item_key": f"ablation|ablation|{prob_name}|{vname}|500|{s}",
                    "suite": "ablation",
                    "problem": prob_name,
                    "variant": vname,
                    "budget": 500,
                    "seed": s,
                    "overrides": ov,
                    "weight": _est_weight("S-HetMOO", 500),
                }
                if vname in EQUIVALENT_DERIVED:
                    eq_m = EQUIVALENT_DERIVED[vname]
                    entry["source_item_key"] = f"phase4|{prob_name}|500|{eq_m}|{s}"
                    w1_derived.append(entry)
                else:
                    w1_fresh.append(entry)

    _write_wave("wave1_eng_and_abl", w1_fresh, w1_reused, w1_derived, seed=202631)

    # ---- Wave 2: All 10 Synthetic Benchmarks @ N in {300, 500} ----
    w2_fresh: List[Dict[str, Any]] = []
    w2_reused: List[Dict[str, Any]] = []
    for b in [300, 500]:
        for p in P4_PROBLEMS:
            for m in P4_METHODS_8:
                for s in range(4000, 4020):
                    entry = {
                        "task_type": "phase4",
                        "item_key": f"phase4|{p}|{b}|{m}|{s}",
                        "problem": p,
                        "budget": b,
                        "method": m,
                        "seed": s,
                        "weight": _est_weight(m, b),
                    }
                    if m in UNTOUCHED_EXTERNAL_BASELINES:
                        w2_reused.append(entry)
                    else:
                        w2_fresh.append(entry)
    _write_wave("wave2_synth_n300_n500", w2_fresh, w2_reused, [], seed=202632)

    # ---- Wave 3: All 10 Synthetic Benchmarks @ N = 800 ----
    w3_fresh: List[Dict[str, Any]] = []
    w3_reused: List[Dict[str, Any]] = []
    for p in P4_PROBLEMS:
        for m in P4_METHODS_8:
            for s in range(4000, 4020):
                entry = {
                    "task_type": "phase4",
                    "item_key": f"phase4|{p}|800|{m}|{s}",
                    "problem": p,
                    "budget": 800,
                    "method": m,
                    "seed": s,
                    "weight": _est_weight(m, 800),
                }
                if m in UNTOUCHED_EXTERNAL_BASELINES:
                    w3_reused.append(entry)
                else:
                    w3_fresh.append(entry)
    _write_wave("wave3_synth_n800", w3_fresh, w3_reused, [], seed=202633)


def build_gate_v3b_manifest() -> None:
    """Fast 165-item Gate-3B confirmation (only updated S-HetMOO family variants; zero slow BoTorch reruns)."""
    gate_items: List[Dict[str, Any]] = []
    gate_seeds = [8001, 8002, 8003, 8004, 8005]

    for m in ["S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO", "R1-ZeroRep-S-HetMOO"]:
        for s in gate_seeds:
            gate_items.append({
                "task_type": "ed24",
                "item_key": f"ed24|500|{m}|{s}",
                "budget": 500,
                "method": m,
                "seed": s,
                "n_oos": 1000,
                "weight": _est_weight(m, 500),
            })
        for b in [500, 800]:
            for s in gate_seeds:
                gate_items.append({
                    "task_type": "microgrid24",
                    "item_key": f"microgrid24|{b}|{m}|{s}",
                    "budget": b,
                    "method": m,
                    "seed": s,
                    "n_oos": 1000,
                    "weight": _est_weight(m, b),
                })

    syn_gate = [
        ("Het-RZDT2", [300, 500, 800], ["S-HetMOO", "R1-ZeroRep-S-HetMOO", "Pooled-S-MOO"]),
        ("HD-Sparse-50", [300, 500, 800], ["S-HetMOO", "R1-ZeroRep-S-HetMOO", "Pooled-S-MOO"]),
        ("HD-Skewed-20", [500], ["S-HetMOO", "R1-ZeroRep-S-HetMOO", "Pooled-S-MOO"]),
        ("HD-Nonlin-20", [500], ["S-HetMOO", "R1-ZeroRep-S-HetMOO", "Pooled-S-MOO"]),
        ("Homo-Null-20", [500], ["S-HetMOO", "Pooled-S-MOO", "R1-ZeroRep-S-HetMOO"]),
    ]
    for prob, budgets, methods in syn_gate:
        for b in budgets:
            for m in methods:
                for s in gate_seeds:
                    gate_items.append({
                        "task_type": "phase4",
                        "item_key": f"phase4|{prob}|{b}|{m}|{s}",
                        "problem": prob,
                        "budget": b,
                        "method": m,
                        "seed": s,
                        "weight": _est_weight(m, b),
                    })
    _write_wave("gate_v3b_confirm", gate_items, [], [], seed=20261124)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_gate_manifest()
    build_gate_v3b_manifest()
    build_formal_manifests()


if __name__ == "__main__":
    main()
