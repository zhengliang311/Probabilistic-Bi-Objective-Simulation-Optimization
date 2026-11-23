"""
P0 + P1 Submission-Ready Closure Script (Route A Final Zero-Defect Alignment):
  Part A: Refresh ONLY the v2.3-affected Phase 4 runs on seeds 4000..4009 (updating
          phase4_runs.jsonl atomically with backup -> 100% pure S-HetMOO v2.3 across all 1,260 runs!).
  Part B: Run Table 3 Component Ablations & Hyperparameter Sensitivity on EXACT seeds 4000..4009
          (copying exact Full S-HetMOO & Pooled rows from refreshed phase4_runs.jsonl so Tables 1, 2, 3
          are 100.00% digit-for-digit consistent!).
  Part C: Run ED-Staff-24 (v2.3, 1,000-day per-design paired CRN OOS, seeds 6001..6010):
          (C1) N=300 full 7-SOTA row into engineering_cases/results_ed24_v23/
          (C2) N=500 gamma_term in {0.45, 0.55, 0.65, 0.82} HV-vs-CVR Pareto curve vs hetGP-cParEGO!
"""

from __future__ import annotations

import csv
import json
import os
import shutil
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import numpy as np

from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.run_ed24_full import _run_one as _run_ed24_one
from engineering_cases.run_ed24_full import summarize_jsonl as summarize_ed24
from experiments.run_ablations_sensitivity import (
    ABLATION_CONFIGS,
    SENSITIVITY_CONFIGS,
    _run_one as _run_ablsens_one,
    summarize as summarize_ablsens,
)
from experiments.run_phase4_main import _run_one as _run_p4_one
from experiments.run_phase4_main import summarize_jsonl as summarize_p4
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer


ROOT = Path(__file__).resolve().parent.parent


def run_part_a_refresh_phase4_v23(workers: int = 6) -> None:
    """Refresh every Phase 4 (problem, budget, method) cell where v2.2 triggered cal_q > 1.645."""
    p4_dir = ROOT / "experiments" / "results_phase4_local"
    jsonl_p = p4_dir / "phase4_runs.jsonl"
    backup_p = p4_dir / "phase4_runs_v22_backup.jsonl"
    if not backup_p.exists():
        shutil.copy2(jsonl_p, backup_p)
        print(f"[Part A] Backed up original v2.2 runs -> {backup_p}", flush=True)

    # Exact affected (problem, budget, method) cells from forensic scan
    affected_cells: List[Tuple[str, int, str]] = [
        ("HD-Skewed-20", 300, "S-HetMOO"),
        ("HD-Skewed-20", 300, "Pooled-S-MOO"),
        ("HD-Skewed-20", 500, "S-HetMOO"),
        ("HD-Skewed-20", 500, "Pooled-S-MOO"),
        ("HD-Skewed-20", 500, "R1-ZeroRep-S-HetMOO"),
        ("HD-Skewed-20", 800, "S-HetMOO"),
        ("HD-Skewed-20", 800, "Pooled-S-MOO"),
        ("HD-Sparse-50", 300, "S-HetMOO"),
        ("HD-Sparse-50", 300, "Pooled-S-MOO"),
        ("HD-Spectral-30-Permuted", 500, "S-HetMOO"),
        ("HD-Spectral-30-Permuted", 500, "Pooled-S-MOO"),
        ("Het-RZDT1", 500, "S-HetMOO"),
    ]
    seeds = list(range(4000, 4010))
    patch_p = p4_dir / "phase4_v23_patch.jsonl"

    done_patch: Dict[Tuple[str, int, str, int], dict] = {}
    if patch_p.exists():
        for line in patch_p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done_patch[(r["problem"], int(r["budget"]), r["method"], int(r["seed"]))] = r

    jobs = [
        (pr, b, m, s)
        for (pr, b, m) in affected_cells
        for s in seeds
        if (pr, b, m, s) not in done_patch
    ]
    print(f"\n[Part A] Refreshing Phase 4 to 100% pure v2.3: {len(done_patch)} done, {len(jobs)} pending...", flush=True)
    if jobs:
        t0 = time.perf_counter()
        completed = 0
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_run_p4_one, j): j for j in jobs}
            with open(patch_p, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    done_patch[(rec["problem"], int(rec["budget"]), rec["method"], int(rec["seed"]))] = rec
                    completed += 1
                    if completed % 10 == 0 or completed == len(jobs):
                        print(
                            f"  [Part A {completed}/{len(jobs)}] {rec['problem']:22s} N={rec['budget']} "
                            f"{rec['method']:20s} HV={100*rec['hv_ratio']:.2f}% CVR={100*rec['cvr']:.1f}% "
                            f"({(time.perf_counter()-t0)/60:.1f}m)",
                            flush=True,
                        )

    # Atomically merge patch into phase4_runs.jsonl
    old_rows = [json.loads(l) for l in backup_p.read_text(encoding="utf-8").splitlines() if l.strip()]
    merged: List[dict] = []
    replaced = 0
    for r in old_rows:
        key = (r["problem"], int(r["budget"]), r["method"], int(r["seed"]))
        if key in done_patch:
            merged.append(done_patch[key])
            replaced += 1
        else:
            merged.append(r)

    tmp_p = p4_dir / "phase4_runs.jsonl.tmp"
    with open(tmp_p, "w", encoding="utf-8") as f:
        for r in merged:
            f.write(json.dumps(r) + "\n")
    tmp_p.replace(jsonl_p)
    print(f"[Part A] Merged {replaced} v2.3 records into {jsonl_p} (total={len(merged)}). Rebuilding summaries...", flush=True)
    summarize_p4(jsonl_p, p4_dir)


def run_part_b_ablsens_s4000(workers: int = 6) -> None:
    """Run Table 3 Ablations & Sensitivity on EXACT seeds 4000..4009 aligned with Tables 1-2."""
    p4_rows = [
        json.loads(l)
        for l in (ROOT / "experiments" / "results_phase4_local" / "phase4_runs.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if l.strip()
    ]
    p4_lut = {(r["problem"], int(r["budget"]), r["method"], int(r["seed"])): r for r in p4_rows}

    out_dir = ROOT / "experiments" / "results_ablations_sensitivity_s4000"
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_p = out_dir / "ablations_sensitivity_runs.jsonl"

    done: Set[Tuple[str, str, str, int]] = set()
    if jsonl_p.exists():
        for line in jsonl_p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["suite"], r["problem"], r["variant"], int(r["seed"])))

    seeds = list(range(4000, 4010))
    # First seed exact matching rows directly from refreshed Phase 4 v2.3 JSONL!
    reuse_map = [
        ("sensitivity", "HD-Sparse-50", "Default (r0=3, 19/69/12, g=0.72)", "S-HetMOO"),
        ("sensitivity", "HD-Nonlin-20", "Default (r0=3, 19/69/12, g=0.72)", "S-HetMOO"),
        ("ablation", "HD-Nonlin-20", "Full S-HetMOO (v2.3)", "S-HetMOO"),
        ("ablation", "HD-Nonlin-20", "NoHet (Pooled-S-MOO)", "Pooled-S-MOO"),
        ("ablation", "HD-Skewed-20", "Full S-HetMOO (v2.3)", "S-HetMOO"),
        ("ablation", "HD-Skewed-20", "NoHet (Pooled-S-MOO)", "Pooled-S-MOO"),
        ("ablation", "HD-Spectral-30", "Full S-HetMOO (v2.3)", "S-HetMOO"),
        ("ablation", "HD-Spectral-30", "NoHet (Pooled-S-MOO)", "Pooled-S-MOO"),
    ]
    seeded_cnt = 0
    with open(jsonl_p, "a", encoding="utf-8") as out_f:
        for suite_tag, prob_name, var_name, p4_method in reuse_map:
            for s in seeds:
                if (suite_tag, prob_name, var_name, s) not in done:
                    src = p4_lut[(prob_name, 500, p4_method, s)]
                    rec = {
                        "suite": suite_tag,
                        "problem": prob_name,
                        "variant": var_name,
                        "budget": 500,
                        "seed": s,
                        "hv_ratio": src["hv_ratio"],
                        "igd": src.get("igd_feas"),
                        "cvr": src["cvr"],
                        "max_viol": src["max_viol"] if src["max_viol"] is not None else 0.0,
                        "logvar3_rmse": src["logvar3_rmse"],
                        "calibrated_q": round(float(src.get("extra", {}).get("calibrated_q", 1.645)), 4),
                        "shrinkage_rho3": round(float(src.get("extra", {}).get("shrinkage_rho3", 0.0)), 4),
                        "wall_sec": src["wall_time_sec"],
                    }
                    out_f.write(json.dumps(rec) + "\n")
                    done.add((suite_tag, prob_name, var_name, s))
                    seeded_cnt += 1
    print(f"\n[Part B] Seeded {seeded_cnt} exact Table 1/2 rows into {jsonl_p} (100% consistent!).", flush=True)

    jobs: List[Tuple[str, str, str, int, int, Dict[str, Any]]] = []
    for prob_name in ("HD-Sparse-50", "HD-Nonlin-20"):
        for vname, ov in SENSITIVITY_CONFIGS.items():
            for s in seeds:
                if ("sensitivity", prob_name, vname, s) not in done:
                    jobs.append(("sensitivity", prob_name, vname, 500, s, ov))

    ablation_plan = [
        ("HD-Nonlin-20", ["NoRep-NoOCBA"]),
        ("HD-Skewed-20", ["NoTailCal (GaussPlugin)", "NoRep-NoOCBA"]),
        ("HD-Spectral-30", ["NoSpectralPrior (Box)"]),
    ]
    for prob_name, vlist in ablation_plan:
        for vname in vlist:
            ov = ABLATION_CONFIGS[vname]
            for s in seeds:
                if ("ablation", prob_name, vname, s) not in done:
                    jobs.append(("ablation", prob_name, vname, 500, s, ov))

    print(f"[Part B] Running {len(jobs)} remaining Table 3 runs on seeds 4000..4009...", flush=True)
    if jobs:
        t0 = time.perf_counter()
        completed = 0
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_run_ablsens_one, j): j for j in jobs}
            with open(jsonl_p, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    completed += 1
                    if completed % 15 == 0 or completed == len(jobs):
                        print(
                            f"  [Part B {completed}/{len(jobs)}] {rec['suite']} {rec['problem']:14s} "
                            f"{rec['variant']:26s} HV={100*rec['hv_ratio']:.2f}% CVR={100*rec['cvr']:.1f}% "
                            f"({(time.perf_counter()-t0)/60:.1f}m)",
                            flush=True,
                        )
    summarize_ablsens(jsonl_p, out_dir)


def _run_ed24_gamma_one(job: Tuple[float, int, int]) -> Dict[str, Any]:
    gamma, seed, n_oos = job
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"

    prob = EDStaffing24Problem(tau_p90_wait_hr=0.75, alpha=0.05)
    cfg = SHetMOOConfig(total_budget=500, terminal_pfeas_thresh=float(gamma))
    res = SHetMOOOptimizer(prob, cfg, method_name=f"S-HetMOO(g={gamma:.2f})").run(seed=seed)
    rec_x = np.unique(res.recommended_x, axis=0)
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
        "seed": seed,
        "n_rec": int(len(rec_x)),
        "oos_hv_tol": round(float(hv_tol), 6),
        "oos_hv_strict": round(float(hv_strict), 6),
        "oos_cvr_tol": round(float(1.0 - np.mean(feas_tol)), 6),
        "oos_mean_viol": round(float(np.mean(viol_oos)), 6),
        "oos_max_viol": round(float(np.max(viol_oos)), 6),
        "wall_sec": round(float(res.wall_time_sec), 2),
    }


def run_part_c_ed24_n300_and_gamma_sweep(workers: int = 6) -> None:
    """(C1) ED-Staff-24 N=300 full 7-SOTA row + (C2) N=500 gamma_term HV-CVR Pareto curve."""
    out_dir = ROOT / "engineering_cases" / "results_ed24_v23"
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_p = out_dir / "ed24_runs.jsonl"

    done: Set[Tuple[int, str, int]] = set()
    if jsonl_p.exists():
        for line in jsonl_p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((int(r["budget"]), r["method"], int(r["seed"])))

    methods = [
        "S-HetMOO",
        "GaussPlugin-S-HetMOO",
        "BoTorch-qLogNEHVI",
        "hetGP-cParEGO",
        "Pooled-S-MOO",
        "Tan-GPR-KG-Fixed",
        "MORBO-c",
    ]
    seeds = list(range(6001, 6011))
    jobs_c1 = [(300, m, s, 1000) for m in methods for s in seeds if (300, m, s) not in done]
    print(f"\n[Part C1] ED-Staff-24 N=300 (1,000-day CRN): {len(jobs_c1)} pending...", flush=True)
    if jobs_c1:
        t0 = time.perf_counter()
        completed = 0
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_run_ed24_one, j): j for j in jobs_c1}
            with open(jsonl_p, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    completed += 1
                    if completed % 10 == 0 or completed == len(jobs_c1):
                        print(
                            f"  [Part C1 {completed}/{len(jobs_c1)}] N=300 {rec['method']:20s} "
                            f"s={rec['seed']} HV={rec['oos_hv_tol']:.4f} CVR={rec['oos_cvr_tol']:.3f} "
                            f"({(time.perf_counter()-t0)/60:.1f}m)",
                            flush=True,
                        )
    summarize_ed24(jsonl_p, out_dir)

    # Part C2: gamma_term sweep at N=500 (1,000-day CRN)
    g_jsonl = out_dir / "ed24_gamma_sweep.jsonl"
    done_g: Set[Tuple[float, int]] = set()
    if g_jsonl.exists():
        for line in g_jsonl.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done_g.add((round(float(r["gamma"]), 2), int(r["seed"])))

    gammas = [0.45, 0.55, 0.65, 0.82]
    jobs_c2 = [(g, s, 1000) for g in gammas for s in seeds if (round(g, 2), s) not in done_g]
    print(f"\n[Part C2] ED-Staff-24 N=500 gamma_term HV-CVR Pareto sweep: {len(jobs_c2)} pending...", flush=True)
    if jobs_c2:
        t0 = time.perf_counter()
        completed = 0
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_run_ed24_gamma_one, j): j for j in jobs_c2}
            with open(g_jsonl, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    completed += 1
                    if completed % 10 == 0 or completed == len(jobs_c2):
                        print(
                            f"  [Part C2 {completed}/{len(jobs_c2)}] g={rec['gamma']:.2f} "
                            f"s={rec['seed']} HV={rec['oos_hv_tol']:.4f} CVR={rec['oos_cvr_tol']:.3f} "
                            f"({(time.perf_counter()-t0)/60:.1f}m)",
                            flush=True,
                        )

    # Summarize gamma sweep (including default g=0.72 from ed24_runs.jsonl!)
    g_recs = [json.loads(l) for l in g_jsonl.read_text(encoding="utf-8").splitlines() if l.strip()]
    for line in jsonl_p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if int(r["budget"]) == 500 and r["method"] == "S-HetMOO":
                g_recs.append(
                    {
                        "gamma": 0.72,
                        "seed": r["seed"],
                        "n_rec": r["n_rec"],
                        "oos_hv_tol": r["oos_hv_tol"],
                        "oos_hv_strict": r["oos_hv_strict"],
                        "oos_cvr_tol": r["oos_cvr_tol"],
                        "oos_mean_viol": r["oos_mean_viol"],
                        "oos_max_viol": r["oos_max_viol"],
                        "wall_sec": r["wall_time_sec"],
                    }
                )
    by_g: Dict[float, List[dict]] = {}
    for r in g_recs:
        by_g.setdefault(round(float(r["gamma"]), 2), []).append(r)

    rows = []
    print("\n=== ED-Staff-24 N=500 Gamma-Threshold Risk-Efficiency Frontier (10 Seeds, 1,000-Day CRN) ===")
    for g, items in sorted(by_g.items()):
        row = {
            "gamma": g,
            "n_seeds": len(items),
            "hv_tol_mean": round(float(np.mean([x["oos_hv_tol"] for x in items])), 4),
            "hv_tol_std": round(float(np.std([x["oos_hv_tol"] for x in items], ddof=1)), 4),
            "hv_strict_mean": round(float(np.mean([x["oos_hv_strict"] for x in items])), 4),
            "cvr_tol_mean": round(float(np.mean([x["oos_cvr_tol"] for x in items])), 4),
            "mean_viol": round(float(np.mean([x["oos_mean_viol"] for x in items])), 4),
            "max_viol": round(float(np.mean([x["oos_max_viol"] for x in items])), 4),
        }
        rows.append(row)
        print(
            f"  gamma={g:.2f} | HV(tol)={row['hv_tol_mean']:.4f}±{row['hv_tol_std']:.4f} "
            f"| HV(5%)={row['hv_strict_mean']:.4f} | CVR={row['cvr_tol_mean']:.3f} "
            f"| mViol={row['mean_viol']:.3f} | MaxV={row['max_viol']:.4f}"
        )
    with open(out_dir / "ed24_gamma_sweep_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    t_start = time.perf_counter()
    run_part_a_refresh_phase4_v23(workers=6)
    run_part_b_ablsens_s4000(workers=6)
    run_part_c_ed24_n300_and_gamma_sweep(workers=6)
    print(f"\n[ALL P0+P1 CLOSURE EXPERIMENTS COMPLETE] Elapsed: {(time.perf_counter()-t_start)/60:.1f} min", flush=True)
