"""Independent disjoint-seed Pilot Gate for OR-v4 (seeds 9001..9006, 0% overlap with formal seeds).

Compares S-HetMOO (OR-v4), Pooled-S-MOO (OR-v4), and unchanged R1-ZeroRep-S-HetMOO across:
  1) 7 diagnostic synthetic benchmarks at N in {300, 500} (6 disjoint seeds each)
  2) Both 24D operational case studies (ED-Staff-24, Microgrid-BESS-24) at N = 500 (6 disjoint seeds each, 1,000 OOS scenarios)
"""

from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from baselines.sota_baselines import run_r1_zero_rep_s_hetmoo, wrap_s_hetmoo
from benchmarks.synthetic_suite import build_synthetic_suite
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from s_hetmoo.optimizer import SHetMOOConfig

DIAG_SYNTH = [
    "HD-Nonlin-20",
    "HD-Skewed-20",
    "HD-Sparse-50",
    "HD-Spectral-30",
    "Het-RZDT2",
    "Het-RZDT5-Smooth",
    "Homo-Null-20",
]
PILOT_SEEDS = [9001, 9002, 9003, 9004, 9005, 9006]


def _eval_synth_task(task: Dict[str, Any]) -> Dict[str, Any]:
    from experiments.run_phase4_main import _run_one

    pname = task["problem"]
    budget = task["budget"]
    method = task["method"]
    seed = task["seed"]
    m_map = {
        "S-HetMOO-v4": "S-HetMOO",
        "Pooled-v4": "Pooled-S-MOO",
        "R1-ZeroRep": "R1-ZeroRep-S-HetMOO",
    }
    rec = _run_one((pname, budget, m_map[method], seed))
    extra = rec.get("extra", {}) or {}
    return {
        "suite": "synth",
        "problem": pname,
        "budget": budget,
        "method": method,
        "seed": seed,
        "hv_ratio": float(rec["hv_ratio"]),
        "cvr": float(rec["cvr"]),
        "lv_rmse": float(rec["logvar3_rmse"]) if rec.get("logvar3_rmse") is not None else float("nan"),
        "rho3": float(extra.get("rho3", 0.0)),
        "s3_used": int(extra.get("s3_ocba", 0)),
        "n_rec": int(rec["n_rec"]),
        "wall_sec": float(rec["wall_time_sec"]),
    }


def _eval_eng_task(task: Dict[str, Any]) -> Dict[str, Any]:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

    pname = task["problem"]
    budget = task["budget"]
    method = task["method"]
    seed = task["seed"]
    prob = EDStaffing24Problem() if pname == "ED-Staff-24" else MicrogridBESS24Problem()

    if method == "R1-ZeroRep":
        res = run_r1_zero_rep_s_hetmoo(prob, total_budget=budget, seed=seed)
    elif method == "Pooled-v4":
        cfg = SHetMOOConfig(total_budget=budget, use_heteroscedastic=False)
        res = wrap_s_hetmoo(prob, cfg, seed=seed, method_name="Pooled-v4")
    else:
        cfg = SHetMOOConfig(total_budget=budget, use_heteroscedastic=True)
        res = wrap_s_hetmoo(prob, cfg, seed=seed, method_name="S-HetMOO-v4")

    X_rec = np.atleast_2d(res.recommended_x)
    f12, viol, _ = prob.evaluate_oos(X_rec, n_oos=1000, seed=50000 + seed)
    feas_strict = viol <= 0.05 + 1e-12
    hv_strict = compute_hv_2d(f12[feas_strict], prob.hv_ref) if np.any(feas_strict) else 0.0
    cvr_strict = float(1.0 - np.mean(feas_strict))
    all_feas = float(np.all(feas_strict))
    max_viol = float(np.max(viol))

    return {
        "suite": "eng",
        "problem": pname,
        "budget": budget,
        "method": method,
        "seed": seed,
        "hv_strict": hv_strict,
        "cvr_strict": cvr_strict,
        "all_feas": all_feas,
        "max_viol": max_viol,
        "n_rec": int(len(X_rec)),
        "rho3": float(res.extra.get("rho3", 0.0)),
        "cal_q": float(res.extra.get("calibrated_q", 1.645)),
        "s3_used": int(res.extra.get("s3_ocba", 0)),
        "wall_sec": float(res.wall_time_sec),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-seeds", type=int, default=4)
    parser.add_argument("--synth-budgets", type=int, nargs="+", default=[300])
    parser.add_argument("--eng-budget", type=int, default=500)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--reuse-r1", action="store_true")
    args = parser.parse_args()

    out_path = Path("results_or_v4_pilot_20261124/pilot_gate_results.json")
    reused_r1: List[Dict[str, Any]] = []
    run_methods = ["S-HetMOO-v4", "Pooled-v4", "R1-ZeroRep"]
    if args.reuse_r1 and out_path.exists():
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        reused_r1 = [r for r in prev if r["method"] == "R1-ZeroRep"]
        run_methods = ["S-HetMOO-v4", "Pooled-v4"]
        print(f"Reusing {len(reused_r1)} bitwise-unchanged R1-ZeroRep rows from previous pilot.", flush=True)

    seeds = list(range(9001, 9001 + args.n_seeds))
    t0 = time.perf_counter()
    synth_tasks = [
        {"problem": p, "budget": b, "method": m, "seed": s}
        for p in DIAG_SYNTH
        for b in args.synth_budgets
        for m in run_methods
        for s in seeds
    ]
    eng_tasks = [
        {"problem": p, "budget": args.eng_budget, "method": m, "seed": s}
        for p in ("ED-Staff-24", "Microgrid-BESS-24")
        for m in run_methods
        for s in seeds
    ]
    print(f"Dispatching {len(synth_tasks)} synth + {len(eng_tasks)} eng pilot runs (seeds={seeds})...", flush=True)

    rows: List[Dict[str, Any]] = list(reused_r1)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(_eval_synth_task, t) for t in synth_tasks] + [
            ex.submit(_eval_eng_task, t) for t in eng_tasks
        ]
        done = 0
        for fut in as_completed(futs):
            rows.append(fut.result())
            done += 1
            if done % 10 == 0 or done == len(futs):
                print(f"  progress: {done}/{len(futs)} ({time.perf_counter() - t0:.1f}s)", flush=True)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    # Print crisp summaries
    print(f"\n=== SYNTHETIC PILOT SUMMARY ({len(seeds)} disjoint seeds {seeds[0]}..{seeds[-1]}) ===")
    for b in args.synth_budgets:
        print(f"\n--- Budget N={b} ---")
        print(f"{'Problem':18s} | {'Method':12s} | {'HV%':7s} | {'CVR%':6s} | {'lvRMSE':6s} | {'rho3':5s} | {'s3':4s}")
        for p in DIAG_SYNTH:
            for m in ("S-HetMOO-v4", "Pooled-v4", "R1-ZeroRep"):
                sub = [r for r in rows if r["suite"] == "synth" and r["problem"] == p and r["budget"] == b and r["method"] == m]
                print(
                    f"{p:18s} | {m:12s} | {100*np.mean([r['hv_ratio'] for r in sub]):6.2f}% | "
                    f"{100*np.mean([r['cvr'] for r in sub]):5.2f}% | "
                    f"{np.mean([r['lv_rmse'] for r in sub]):6.3f} | "
                    f"{np.mean([r['rho3'] for r in sub]):5.2f} | "
                    f"{np.mean([r['s3_used'] for r in sub]):4.1f}"
                )
        print("  -- 7-Problem Mean --")
        for m in ("S-HetMOO-v4", "Pooled-v4", "R1-ZeroRep"):
            sub = [r for r in rows if r["suite"] == "synth" and r["budget"] == b and r["method"] == m]
            print(
                f"  {'MEAN(7)':16s} | {m:12s} | {100*np.mean([r['hv_ratio'] for r in sub]):6.2f}% | "
                f"{100*np.mean([r['cvr'] for r in sub]):5.2f}% | "
                f"{np.mean([r['lv_rmse'] for r in sub]):6.3f} | "
                f"{np.mean([r['rho3'] for r in sub]):5.2f} | "
                f"{np.mean([r['s3_used'] for r in sub]):4.1f}"
            )

    print(f"\n=== OPERATIONAL PILOT SUMMARY (N={args.eng_budget}, {len(seeds)} disjoint seeds {seeds[0]}..{seeds[-1]}, 1000 OOS) ===")
    print(f"{'Problem':18s} | {'Method':12s} | {'HV_str':7s} | {'CVR%':6s} | {'AllF%':5s} | {'MnMax%':6s} | {'WstMax%':7s} | {'nRec':5s} | {'rho3':5s}")
    for p in ("ED-Staff-24", "Microgrid-BESS-24"):
        for m in ("S-HetMOO-v4", "Pooled-v4", "R1-ZeroRep"):
            sub = [r for r in rows if r["suite"] == "eng" and r["problem"] == p and r["method"] == m]
            print(
                f"{p:18s} | {m:12s} | {np.mean([r['hv_strict'] for r in sub]):7.4f} | "
                f"{100*np.mean([r['cvr_strict'] for r in sub]):5.2f}% | "
                f"{100*np.mean([r['all_feas'] for r in sub]):4.1f}% | "
                f"{100*np.mean([r['max_viol'] for r in sub]):5.2f}% | "
                f"{100*np.max([r['max_viol'] for r in sub]):6.2f}% | "
                f"{np.mean([r['n_rec'] for r in sub]):5.2f} | "
                f"{np.mean([r['rho3'] for r in sub]):5.2f}"
            )
    print(f"\nTotal pilot elapsed: {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
