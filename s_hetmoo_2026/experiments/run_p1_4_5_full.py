"""
Master Resumable Orchestrator for P1-4 + P1-5 Full Operations Research Scale-Up:
  - Real Official 2024 CAISO Historical CSV (`data/caiso_2024/caiso_2024_hourly_sp15.csv`)
  - Genuine BoTorch/Pyro NUTS `SAASBO-cMOO` Baseline (Eriksson & Jankowiak 2021, UAI)
  - 20 Macro-Replication Seeds across ALL Tables (Synthetic, Ablations, ED-Staff-24, Microgrid-BESS-24)
  - Full 3-Budget Scaling N in {300, 500, 800} across ALL 10 Synthetic + BOTH 24D Engineering Cases

Stages (independently resumable via line-by-line JSONL checkpointing):
  A  : Microgrid-BESS-24 (Real CAISO 2024 CSV, disjoint train/OOS, 1000-day CRN)
       20 seeds (7001..7020) x N in {300, 500, 800} x 8 methods = 480 runs
  B  : ED-Staff-24 (1000-day CRN, reuses 140 verified v2.3 runs from results_ed24_v23)
       20 seeds (6001..6020) x N in {300, 500, 800} x 8 methods = 480 runs
       + 20-seed gamma_term risk-frontier sweep at N=500
  C  : Table 3 Component Ablations & Hyperparameter Sensitivity (reuses 240 verified v2.3 runs)
       20 seeds (4000..4019) at N=500 = 480 runs (exact seed sync with Phase 4!)
  D1 : Phase 4 Core Synthetic Tables 1 & 2 (reuses 1,260 verified v2.3 runs)
       10 benchmarks @ N=500 + 4 flagship @ N in {300, 800} x 8 methods x 20 seeds (4000..4019) = 2,880 runs
  D2 : Phase 4 Remaining 6 Synthetic Benchmarks @ N in {300, 800} x 8 methods x 20 seeds = 1,920 runs
       (Completes the full 10 x 3 x 8 x 20 = 4,800-run synthetic tensor!)

Usage:
  python -u -m experiments.run_p1_4_5_full --stages A B C --workers 7
  python -u -m experiments.run_p1_4_5_full --stages D1 --workers 7
  python -u -m experiments.run_p1_4_5_full --stages D2 --workers 7
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import numpy as np

from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.run_ed24_full import (
    _run_one as _run_ed_one,
    summarize_jsonl as summarize_ed,
)
from engineering_cases.run_microgrid24_full import (
    _run_one as _run_mg_one,
    summarize_jsonl as summarize_mg,
)
from experiments.run_phase4_main import (
    DEFAULT_PROBLEMS as P4_ALL_PROBLEMS,
    _run_one as _run_p4_one,
    summarize_jsonl as summarize_p4,
)
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from baselines.sota_baselines import wrap_s_hetmoo
from s_hetmoo.optimizer import SHetMOOConfig


ROOT = Path(__file__).resolve().parent.parent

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

P4_FLAGSHIP_4 = ["HD-Sparse-50", "HD-Nonlin-20", "HD-Skewed-20", "Homo-Null-20"]
P4_OTHER_6 = [p for p in P4_ALL_PROBLEMS if p not in P4_FLAGSHIP_4]


def _run_ed_gamma_one(job: Tuple[float, int, int, int]) -> Dict[str, Any]:
    gamma, budget, seed, n_oos = job
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"
    prob = EDStaffing24Problem(tau_p90_wait_hr=0.75, alpha=0.05)
    label = f"S-HetMOO(g={gamma:.2f})"
    res = wrap_s_hetmoo(
        prob,
        SHetMOOConfig(total_budget=budget, terminal_pfeas_thresh=gamma),
        seed,
        label,
    )
    rec_x = np.unique(res.recommended_x, axis=0)
    oos_started = time.perf_counter()
    f12_oos, viol_oos, _ = prob.evaluate_oos(rec_x, n_oos=n_oos, seed=880000 + seed)
    feas_strict = viol_oos <= prob.alpha + 1e-9
    feas_tol = viol_oos <= prob.alpha + 0.015
    hv_strict = (
        compute_hv_2d(f12_oos[feas_strict][pareto_nondominated_mask(f12_oos[feas_strict])], prob.hv_ref)
        if np.any(feas_strict)
        else 0.0
    )
    hv_tol = (
        compute_hv_2d(f12_oos[feas_tol][pareto_nondominated_mask(f12_oos[feas_tol])], prob.hv_ref)
        if np.any(feas_tol)
        else 0.0
    )
    return {
        "gamma": round(float(gamma), 2),
        "budget": int(budget),
        "total_evals": int(res.total_evals),
        "n_oos": int(n_oos),
        "oos_evals": int(n_oos * len(rec_x)),
        "total_physical_evals": int(res.total_evals + n_oos * len(rec_x)),
        "oos_wall_sec": round(time.perf_counter() - oos_started, 4),
        "recommended_x": rec_x.tolist(),
        "oos_f12": f12_oos.tolist(),
        "oos_viol_probs": viol_oos.tolist(),
        "n_feas_strict": int(np.sum(feas_strict)),
        "n_feas_tol": int(np.sum(feas_tol)),
        "oos_cvr_strict": round(float(1.0 - np.mean(feas_strict)), 6),
        "seed": int(seed),
        "n_rec": int(len(rec_x)),
        "oos_hv_tol": round(float(hv_tol), 6),
        "oos_hv_strict": round(float(hv_strict), 6),
        "oos_cvr_tol": round(float(1.0 - np.mean(feas_tol)), 6),
        "oos_mean_viol": round(float(np.mean(viol_oos)), 6),
        "oos_max_viol": round(float(np.max(viol_oos)), 6),
        "wall_sec": round(float(res.wall_time_sec), 2),
    }


def run_stage_A(workers: int) -> None:
    """Stage A: Real CAISO 2024 CSV Microgrid-BESS-24 (20 seeds x {300,500,800} x 8 methods)."""
    out_dir = ROOT / "engineering_cases" / "results_microgrid24_caiso2024_20seeds"
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "microgrid24_runs.jsonl"

    done: Set[Tuple[int, str, int]] = set()
    if jsonl_path.exists():
        with open(jsonl_path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    done.add((int(r["budget"]), r["method"], int(r["seed"])))

    seeds = list(range(7001, 7021))
    budgets = [300, 500, 800]
    pending = [
        (b, m, s, 1000)
        for b in budgets
        for m in ENG_METHODS_8
        for s in seeds
        if (b, m, s) not in done
    ]
    print(f"\n[Stage A: Microgrid-BESS-24 Real CAISO 2024] {len(done)} done, {len(pending)} pending (workers={workers})", flush=True)
    if pending:
        t0 = time.perf_counter()
        completed = 0
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_run_mg_one, job): job for job in pending}
            with open(jsonl_path, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    completed += 1
                    if completed % 15 == 0 or completed == len(pending):
                        print(
                            f"  [Stage A {completed}/{len(pending)}] N={rec['budget']} {rec['method']:20s} "
                            f"s={rec['seed']} HV={rec['oos_hv_tol']:.5f} mV={rec['oos_mean_viol']:.3f} "
                            f"({(time.perf_counter()-t0)/60:.1f}m)",
                            flush=True,
                        )
    summarize_mg(jsonl_path, out_dir)


def run_stage_B(workers: int) -> None:
    """Stage B: ED-Staff-24 (20 seeds x {300,500,800} x 8 methods + 20-seed gamma frontier)."""
    out_dir = ROOT / "engineering_cases" / "results_ed24_v23_20seeds"
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "ed24_runs.jsonl"
    gamma_jsonl = out_dir / "ed24_gamma_sweep.jsonl"

    # Seed from already-verified 10-seed v2.3 1,000-day CRN runs (zero wasted compute)
    prev_dir = ROOT / "engineering_cases" / "results_ed24_v23"
    if not jsonl_path.exists() and (prev_dir / "ed24_runs.jsonl").exists():
        shutil.copy2(prev_dir / "ed24_runs.jsonl", jsonl_path)
        print("  [Stage B] Seeded 140 verified v2.3 runs from results_ed24_v23/ed24_runs.jsonl", flush=True)
    if not gamma_jsonl.exists() and (prev_dir / "ed24_gamma_sweep.jsonl").exists():
        shutil.copy2(prev_dir / "ed24_gamma_sweep.jsonl", gamma_jsonl)
        print("  [Stage B] Seeded 40 verified gamma sweep runs from results_ed24_v23/ed24_gamma_sweep.jsonl", flush=True)

    done: Set[Tuple[int, str, int]] = set()
    if jsonl_path.exists():
        with open(jsonl_path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    done.add((int(r["budget"]), r["method"], int(r["seed"])))

    seeds = list(range(6001, 6021))
    budgets = [300, 500, 800]
    pending = [
        (b, m, s, 1000)
        for b in budgets
        for m in ENG_METHODS_8
        for s in seeds
        if (b, m, s) not in done
    ]
    print(f"\n[Stage B: ED-Staff-24 20-Seed + N=800] {len(done)} done, {len(pending)} pending (workers={workers})", flush=True)
    if pending:
        t0 = time.perf_counter()
        completed = 0
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_run_ed_one, job): job for job in pending}
            with open(jsonl_path, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    completed += 1
                    if completed % 15 == 0 or completed == len(pending):
                        print(
                            f"  [Stage B {completed}/{len(pending)}] N={rec['budget']} {rec['method']:20s} "
                            f"s={rec['seed']} HV={rec['oos_hv_tol']:.4f} mV={rec['oos_mean_viol']:.3f} "
                            f"({(time.perf_counter()-t0)/60:.1f}m)",
                            flush=True,
                        )
    summarize_ed(jsonl_path, out_dir)

    # Gamma frontier sweep at N=500 across 20 seeds (gammas != 0.72; 0.72 is S-HetMOO itself)
    done_g: Set[Tuple[float, int]] = set()
    if gamma_jsonl.exists():
        with open(gamma_jsonl, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    done_g.add((round(float(r["gamma"]), 2), int(r["seed"])))
    pending_g = [
        (g, 500, s, 1000)
        for g in [0.45, 0.55, 0.65, 0.82]
        for s in seeds
        if (round(g, 2), s) not in done_g
    ]
    print(f"  [Stage B-gamma] {len(done_g)} done, {len(pending_g)} pending", flush=True)
    if pending_g:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_run_ed_gamma_one, job): job for job in pending_g}
            with open(gamma_jsonl, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()

    # Summarize gamma frontier including gamma=0.72 from main runs
    g_recs = []
    with open(gamma_jsonl, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                g_recs.append(json.loads(line))
    with open(jsonl_path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                if int(r["budget"]) == 500 and r["method"] == "S-HetMOO":
                    g_recs.append({
                        "gamma": 0.72, "budget": 500, "method": "S-HetMOO(g=0.72)",
                        "seed": int(r["seed"]), "oos_hv_tol": r["oos_hv_tol"],
                        "oos_hv_strict": r["oos_hv_strict"], "oos_cvr_tol": r["oos_cvr_tol"],
                        "oos_mean_viol": r["oos_mean_viol"], "oos_max_viol": r["oos_max_viol"],
                        "wall_time_sec": r["wall_time_sec"],
                    })
    rows = []
    for g in [0.45, 0.55, 0.65, 0.72, 0.82]:
        sub = [x for x in g_recs if abs(float(x["gamma"]) - g) < 1e-4]
        if sub:
            rows.append({
                "gamma_term": g,
                "n_seeds": len(sub),
                "oos_hv_tol_mean": round(float(np.mean([x["oos_hv_tol"] for x in sub])), 4),
                "oos_hv_tol_std": round(float(np.std([x["oos_hv_tol"] for x in sub], ddof=1)), 4) if len(sub) > 1 else 0.0,
                "oos_hv_strict_mean": round(float(np.mean([x["oos_hv_strict"] for x in sub])), 4),
                "oos_cvr_tol_mean": round(float(np.mean([x["oos_cvr_tol"] for x in sub])), 4),
                "oos_mean_viol": round(float(np.mean([x["oos_mean_viol"] for x in sub])), 4),
                "oos_max_viol": round(float(np.mean([x["oos_max_viol"] for x in sub])), 4),
            })
    with open(out_dir / "ed24_gamma_sweep_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("  [Stage B-gamma Summary]", rows, flush=True)


def run_stage_C(workers: int) -> None:
    """Stage C: Table 3 Component Ablations & Hyperparameter Sensitivity (20 seeds 4000..4019)."""
    out_dir = ROOT / "experiments" / "results_ablations_sensitivity_20seeds"
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "ablations_sensitivity_runs.jsonl"

    prev = ROOT / "experiments" / "results_ablations_sensitivity_s4000" / "ablations_sensitivity_runs.jsonl"
    if not jsonl_path.exists() and prev.exists():
        shutil.copy2(prev, jsonl_path)
        print("  [Stage C] Seeded 240 verified v2.3 runs from results_ablations_sensitivity_s4000", flush=True)

    cmd = [
        sys.executable, "-u", "-m", "experiments.run_ablations_sensitivity",
        "--budget", "500", "--n-seeds", "20", "--seed-start", "4000",
        "--workers", str(workers), "--out-dir", str(out_dir),
    ]
    print(f"\n[Stage C: Table 3 Ablations/Sensitivity 20-Seed] Running {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def _run_phase4_subset(stage_name: str, jobs_spec: List[Tuple[str, int, str, int]], workers: int) -> None:
    out_dir = ROOT / "experiments" / "results_phase4_20seeds"
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "phase4_runs.jsonl"

    prev = ROOT / "experiments" / "results_phase4_local" / "phase4_runs.jsonl"
    if not jsonl_path.exists() and prev.exists():
        shutil.copy2(prev, jsonl_path)
        print(f"  [{stage_name}] Seeded 1,260 verified pure v2.3 runs from results_phase4_local", flush=True)

    done: Set[Tuple[str, int, str, int]] = set()
    if jsonl_path.exists():
        with open(jsonl_path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    done.add((r["problem"], int(r["budget"]), r["method"], int(r["seed"])))

    pending = [j for j in jobs_spec if j not in done]
    print(f"\n[{stage_name}] {len(done)} already in archive, {len(pending)} pending (workers={workers})", flush=True)
    if pending:
        t0 = time.perf_counter()
        completed = 0
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_run_p4_one, job): job for job in pending}
            with open(jsonl_path, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    completed += 1
                    if completed % 25 == 0 or completed == len(pending):
                        print(
                            f"  [{stage_name} {completed}/{len(pending)}] {rec['problem']:22s} "
                            f"N={rec['budget']} {rec['method']:19s} s={rec['seed']} "
                            f"HV%={100*rec['hv_ratio']:.2f} CVR={100*rec['cvr']:.1f}% ({(time.perf_counter()-t0)/60:.1f}m)",
                            flush=True,
                        )
    summarize_p4(jsonl_path, out_dir)


def run_stage_D1(workers: int) -> None:
    """Stage D1: Phase 4 Core Tables 1 & 2 (10@500 + 4 flagship@{300,800}) x 8 methods x 20 seeds."""
    seeds = list(range(4000, 4020))
    jobs: List[Tuple[str, int, str, int]] = []
    # Run fastest budgets first (300 -> 500 -> 800) so progress is immediately visible & resumable
    for p in P4_FLAGSHIP_4:
        for m in P4_METHODS_8:
            for s in seeds:
                jobs.append((p, 300, m, s))
    for p in P4_ALL_PROBLEMS:
        for m in P4_METHODS_8:
            for s in seeds:
                jobs.append((p, 500, m, s))
    for p in P4_FLAGSHIP_4:
        for m in P4_METHODS_8:
            for s in seeds:
                jobs.append((p, 800, m, s))
    _run_phase4_subset("Stage D1: Phase4 Core 20-Seed + SAASBO", jobs, workers)


def run_stage_D2(workers: int) -> None:
    """Stage D2: Remaining 6 Synthetic Benchmarks @ N in {300, 800} x 8 methods x 20 seeds."""
    seeds = list(range(4000, 4020))
    jobs: List[Tuple[str, int, str, int]] = []
    for b in [300, 800]:
        for p in P4_OTHER_6:
            for m in P4_METHODS_8:
                for s in seeds:
                    jobs.append((p, b, m, s))
    _run_phase4_subset("Stage D2: Phase4 Remaining-6 {300,800} 20-Seed", jobs, workers)


def main() -> None:
    parser = argparse.ArgumentParser(description="P1-4 + P1-5 Full 20-Seed / Real CAISO / SAASBO Orchestrator")
    parser.add_argument("--stages", nargs="+", default=["A", "B", "C", "D1", "D2"], choices=["A", "B", "C", "D1", "D2"])
    parser.add_argument("--workers", type=int, default=7)
    args = parser.parse_args()

    dispatch = {
        "A": run_stage_A,
        "B": run_stage_B,
        "C": run_stage_C,
        "D1": run_stage_D1,
        "D2": run_stage_D2,
    }
    t_all = time.perf_counter()
    for st in args.stages:
        dispatch[st](args.workers)
    print(f"\nALL REQUESTED STAGES {args.stages} COMPLETED in {(time.perf_counter()-t_all)/3600:.2f} hours!", flush=True)


if __name__ == "__main__":
    main()
