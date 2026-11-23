"""
Real 45D Official RESCO v1.0 `ingolstadt21` Signal Control Optimization Pilot (N = 300).

Uses canonical calibrated baseline from `ingolstadt21_baseline.json`:
  - D0 = 177.647s (fixed-cohort mean delay, including 120s penalty for unfinished trips)
  - Q0 = 340.931s (fixed-cohort 90th-percentile delay)
  - E0 = 3003.097 kg (total system CO2 emissions including unfinished trips)
  - tau_co2_ratio = 1.1007 (do-no-harm 95th-percentile CO2 reliability SLA: Pr(CO2 <= 1.1007*E0) >= 0.95)
  - Demand perturbation: xi ~ TruncNormal(1.0, 0.10^2, [0.80, 1.25]) + independent SUMO seed

Compares 4 algorithms concurrently (1 process per algorithm, 4 cores) at strict budget N = 300:
  1. S-HetMOO (Graph Laplacian, 39-edge road network prior)
  2. S-HetMOO (Generic Box, ablation without road graph prior)
  3. Pooled-S-MOO (homoscedastic ablation)
  4. Tan-GPR-KG-Fixed (errata-fixed original lineage baseline)

Then evaluates EVERY recommended Pareto front (plus Default-RESCO) on the EXACT SAME
30 independent out-of-sample (OOS) demand scenarios in parallel (6 cores) for apples-to-apples
paired OOS hypervolume, delay reduction, p90 equity gain, and empirical CO2 violation rate!

Run:
    python -m engineering_cases.run_ingolstadt21_pilot --budget 300 --seed 5001
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

from baselines.sota_baselines import TanGPRKGScalableBaseline
from engineering_cases.ingolstadt21_v2 import (
    Ingolstadt21V2Problem,
    extract_decision_space_and_graph,
    prepare_official_resco_v1_mirror,
    simulate_ingolstadt21_once,
)
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer


BASE_DIR = Path(__file__).resolve().parent
BASELINE_JSON = BASE_DIR / "ingolstadt21_baseline.json"
OUT_DIR = BASE_DIR / "results_ingolstadt21_pilot"


def _load_canonical_problem() -> Ingolstadt21V2Problem:
    if BASELINE_JSON.exists():
        cfg = json.loads(BASELINE_JSON.read_text(encoding="utf-8"))["canonical_config"]
        return Ingolstadt21V2Problem(
            tau_co2_ratio=cfg["tau_co2_ratio_do_no_harm"],
            alpha=0.05,
            demand_std=0.10,
            d0_mean_delay=cfg["d0_mean_delay"],
            q0_p90_delay=cfg["q0_p90_delay"],
            e0_co2_kg=cfg["e0_co2_kg"],
        )
    return Ingolstadt21V2Problem()


def _run_arm(args: Tuple[str, int, int, str]) -> Dict[str, Any]:
    arm_name, budget, seed, out_dir_str = args
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    out_dir = Path(out_dir_str)
    arm_file = out_dir / f"arm_{arm_name}_N{budget}_s{seed}.json"
    if arm_file.exists():
        print(f"[Ingolstadt21] Resuming cached arm {arm_name} from {arm_file.name}")
        return json.loads(arm_file.read_text(encoding="utf-8"))

    prob = _load_canonical_problem()
    # Attach per-call trace logger directly onto simulate
    call_log: List[Dict[str, Any]] = []
    orig_sim = prob.simulate
    t_arm0 = time.perf_counter()

    def tracked_sim(x_int: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        y = orig_sim(x_int, rng)
        call_log.append(
            {
                "eval_idx": len(call_log) + 1,
                "x": [int(v) for v in x_int],
                "y": [round(float(v), 5) for v in y],
                "elapsed_sec": round(time.perf_counter() - t_arm0, 1),
            }
        )
        if len(call_log) % 25 == 0:
            print(
                f"  [{arm_name}] eval {len(call_log)}/{budget} | last y=({y[0]:.3f}, {y[1]:.3f}, {y[2]:.3f}) "
                f"| elapsed={(time.perf_counter()-t_arm0)/60:.1f}m",
                flush=True,
            )
        return y

    prob.simulate = tracked_sim  # type: ignore[method-assign]

    if arm_name == "S-HetMOO-Graph":
        cfg = SHetMOOConfig(total_budget=budget, use_structural_skeleton=True)
        res = SHetMOOOptimizer(prob, cfg, graph_adj=prob.graph_adj, method_name=arm_name).run(seed=seed)
        rec_x = np.unique(res.recommended_x, axis=0)
        meta_extra = {
            "avg_decision_ms": round(res.avg_decision_ms, 2),
            "calibrated_q": round(res.calibrated_q, 4),
            "rho3": round(res.shrinkage_rho3, 4),
            "s1": res.n_stage1_evals,
            "s2_new": res.n_stage2_new,
            "s2_rep": res.n_stage2_rep,
            "s3_ocba": res.n_stage3_ocba,
            "active_dims": res.active_dims,
        }
        total_evals = res.total_evals
    elif arm_name == "S-HetMOO-Box":
        cfg = SHetMOOConfig(total_budget=budget, use_structural_skeleton=False)
        res = SHetMOOOptimizer(prob, cfg, graph_adj=None, method_name=arm_name).run(seed=seed)
        rec_x = np.unique(res.recommended_x, axis=0)
        meta_extra = {
            "avg_decision_ms": round(res.avg_decision_ms, 2),
            "calibrated_q": round(res.calibrated_q, 4),
            "rho3": round(res.shrinkage_rho3, 4),
            "active_dims": res.active_dims,
        }
        total_evals = res.total_evals
    elif arm_name == "Pooled-S-MOO":
        cfg = SHetMOOConfig(total_budget=budget, use_heteroscedastic=False, use_structural_skeleton=True)
        res = SHetMOOOptimizer(prob, cfg, graph_adj=prob.graph_adj, method_name=arm_name).run(seed=seed)
        rec_x = np.unique(res.recommended_x, axis=0)
        meta_extra = {
            "avg_decision_ms": round(res.avg_decision_ms, 2),
            "calibrated_q": round(res.calibrated_q, 4),
            "rho3": round(res.shrinkage_rho3, 4),
        }
        total_evals = res.total_evals
    elif arm_name == "Tan-GPR-KG-Fixed":
        res_t = TanGPRKGScalableBaseline(prob, total_budget=budget).run(seed=seed)  # type: ignore[arg-type]
        rec_x = np.unique(res_t.recommended_x, axis=0)
        meta_extra = {"avg_decision_ms": round(res_t.avg_decision_ms, 2)}
        total_evals = res_t.total_evals
    else:
        raise ValueError(f"Unknown arm: {arm_name}")

    # Cap OOS-evaluated recommended front cleanly at 8 evenly spaced solutions if huge
    if len(rec_x) > 8:
        picks = np.unique(np.rint(np.linspace(0, len(rec_x) - 1, 8)).astype(int))
        rec_x = rec_x[picks]

    payload = {
        "arm": arm_name,
        "budget": budget,
        "seed": seed,
        "total_evals": total_evals,
        "wall_sec": round(time.perf_counter() - t_arm0, 2),
        "recommended_x": rec_x.tolist(),
        "extra": meta_extra,
        "trace_len": len(call_log),
        "trace": call_log,
    }
    arm_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"[Ingolstadt21] Finished arm {arm_name} ({total_evals} evals, {len(rec_x)} rec pts, {payload['wall_sec']/60:.1f}m)", flush=True)
    return payload


def _eval_oos_one(args: Tuple[int, List[int], int, float, float, float, float]) -> Tuple[int, List[float]]:
    design_id, x_list, sumo_seed, scale, d0, q0, e0 = args
    net_p, rou_p, _ = prepare_official_resco_v1_mirror()
    var_map, _, _, _, _ = extract_decision_space_and_graph(net_p)
    m = simulate_ingolstadt21_once(
        net_p, rou_p, var_map, np.asarray(x_list, dtype=int), seed=sumo_seed, demand_scale=scale
    )
    return design_id, [m["mean_delay"] / d0, m["p90_delay"] / q0, m["co2_kg"] / e0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--budget", type=int, default=300)
    parser.add_argument("--seed", type=int, default=5001)
    parser.add_argument("--n-oos", type=int, default=20, help="Paired OOS scenarios per recommended design")
    parser.add_argument("--arms", nargs="+", default=["S-HetMOO-Graph", "S-HetMOO-Box", "Pooled-S-MOO", "Tan-GPR-KG-Fixed"])
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prob = _load_canonical_problem()
    print(
        f"[Ingolstadt21 Pilot] d={prob.dim}, N={args.budget}, seed={args.seed}, "
        f"tau={prob.tau_e:.4f}, D0={prob.d0:.1f}s, Q0={prob.q0:.1f}s, E0={prob.e0:.1f}kg",
        flush=True,
    )

    # Phase A: Run all optimization arms concurrently (1 core per arm -> 4 cores total!)
    arm_jobs = [(arm, args.budget, args.seed, str(OUT_DIR)) for arm in args.arms]
    with ProcessPoolExecutor(max_workers=min(len(arm_jobs), 4)) as pool:
        arm_results = list(pool.map(_run_arm, arm_jobs))

    # Phase B: Paired OOS evaluation of all unique recommended designs + Default-RESCO (6 cores parallel!)
    oos_rng = np.random.default_rng(888888)
    oos_scenarios = [
        (int(oos_rng.integers(10_000, 1_000_000_000)), float(np.clip(oos_rng.normal(1.0, 0.10), 0.80, 1.25)))
        for _ in range(args.n_oos)
    ]

    unique_designs: Dict[Tuple[int, ...], int] = {}
    design_list: List[List[int]] = []

    def reg_design(x_l: List[int]) -> int:
        key = tuple(int(v) for v in x_l)
        if key not in unique_designs:
            unique_designs[key] = len(design_list)
            design_list.append(list(key))
        return unique_designs[key]

    default_id = reg_design(prob.x_default.tolist())
    arm_design_ids: Dict[str, List[int]] = {"Default-RESCO": [default_id]}
    for ar in arm_results:
        arm_design_ids[ar["arm"]] = [reg_design(row) for row in ar["recommended_x"]]

    oos_jobs = [
        (did, design_list[did], s_seed, sc, prob.d0, prob.q0, prob.e0)
        for did in range(len(design_list))
        for (s_seed, sc) in oos_scenarios
    ]
    print(
        f"[Ingolstadt21 OOS] Evaluating {len(design_list)} unique designs x {args.n_oos} paired scenarios "
        f"= {len(oos_jobs)} parallel SUMO runs (6 cores)...",
        flush=True,
    )
    t_oos0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=min(os.cpu_count() or 4, 6)) as pool:
        oos_raw = list(pool.map(_eval_oos_one, oos_jobs))
    print(f"[Ingolstadt21 OOS] Finished {len(oos_raw)} OOS sims in {(time.perf_counter()-t_oos0)/60:.1f}m.", flush=True)

    # Aggregate OOS per design
    per_design: Dict[int, List[List[float]]] = {i: [] for i in range(len(design_list))}
    for did, y_vec in oos_raw:
        per_design[did].append(y_vec)

    design_stats = {}
    for did, ys in per_design.items():
        arr = np.asarray(ys, dtype=float)
        design_stats[did] = {
            "f1_mean": float(np.mean(arr[:, 0])),
            "f2_mean": float(np.mean(arr[:, 1])),
            "f3_mean": float(np.mean(arr[:, 2])),
            "f3_std": float(np.std(arr[:, 2], ddof=1)),
            "f3_q95": float(np.quantile(arr[:, 2], 0.95)),
            "viol_rate": float(np.mean(arr[:, 2] > prob.tau_e)),
        }

    # Summarize each arm on paired OOS (strict: infeasible designs viol_rate > 0.10 get 0 HV credit!)
    # Note: for n_oos=20, 1/20 = 0.05 is exact empirical alpha=0.05; 2/20 = 0.10 allows 1 finite-sample draw.
    rows = []
    for arm_name, dids in arm_design_ids.items():
        stats = [design_stats[d] for d in dids]
        feas_strict = [s for s in stats if s["viol_rate"] <= 0.05 + 1e-9]
        feas_tol = [s for s in stats if s["viol_rate"] <= 0.10 + 1e-9]
        hv_strict = (
            compute_hv_2d(np.array([[s["f1_mean"], s["f2_mean"]] for s in feas_strict]), prob.hv_ref)
            if feas_strict
            else 0.0
        )
        hv_tol = (
            compute_hv_2d(np.array([[s["f1_mean"], s["f2_mean"]] for s in feas_tol]), prob.hv_ref)
            if feas_tol
            else 0.0
        )
        best_f1 = min((s["f1_mean"] for s in feas_tol), default=float("nan"))
        best_f2 = min((s["f2_mean"] for s in feas_tol), default=float("nan"))
        cvr_strict = float(1.0 - len(feas_strict) / len(stats)) if stats else 1.0
        max_viol = max((s["viol_rate"] for s in stats), default=1.0)
        mean_viol = float(np.mean([s["viol_rate"] for s in stats])) if stats else 1.0
        row = {
            "arm": arm_name,
            "n_rec": len(dids),
            "n_feas_strict_5pct": len(feas_strict),
            "n_feas_10pct": len(feas_tol),
            "oos_hv_strict": round(hv_strict, 4),
            "oos_hv_10pct": round(hv_tol, 4),
            "best_feas_delay_ratio": round(best_f1, 4) if np.isfinite(best_f1) else None,
            "best_feas_p90_ratio": round(best_f2, 4) if np.isfinite(best_f2) else None,
            "cvr_strict": round(cvr_strict, 4),
            "mean_viol_rate": round(mean_viol, 4),
            "max_viol_rate": round(max_viol, 4),
        }
        rows.append(row)
        print(
            f"  [OOS] {arm_name:18s} | HV(<=5%)={row['oos_hv_strict']:.4f} | HV(<=10%)={row['oos_hv_10pct']:.4f} "
            f"| best_f1={row['best_feas_delay_ratio']} | best_f2={row['best_feas_p90_ratio']} "
            f"| feas={row['n_feas_strict_5pct']}/{row['n_rec']} | meanViol={row['mean_viol_rate']:.3f}"
        )

    summary_out = {
        "budget": args.budget,
        "seed": args.seed,
        "n_oos": args.n_oos,
        "tau_co2_ratio": prob.tau_e,
        "canonical_D0_Q0_E0": [prob.d0, prob.q0, prob.e0],
        "arms_summary": rows,
        "design_stats": {str(k): v for k, v in design_stats.items()},
    }
    (OUT_DIR / f"ingolstadt21_pilot_summary_N{args.budget}_s{args.seed}.json").write_text(
        json.dumps(summary_out, indent=2), encoding="utf-8"
    )
    with open(OUT_DIR / f"ingolstadt21_pilot_summary_N{args.budget}_s{args.seed}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"Saved Ingolstadt21 pilot summary to {OUT_DIR}")


if __name__ == "__main__":
    main()
