"""
Redesigned Official 45D RESCO v1.0 `ingolstadt21` v3 Signal Control Pilot (N = 300).

Uses stratified-calibrated baseline from `ingolstadt21_v3_baseline.json`:
  - f1(x): Major Arterial Corridor Delay (top-8 origin edges, 63.7% flow) / M0
  - f2(x): Local / Cross-Street Spatial Equity Delay (287 minor origins, 36.3% flow) / L0
  - Y3(x, xi): Fleet CO2 Emission Intensity (g CO2 / veh-km) / E_km0
  - Chance constraint: Pr(Y3 <= tau_e) >= 0.95 (do-no-harm 95th-percentile SLA)
  - Demand perturbation: xi ~ TruncNormal(1.0, 0.07^2, [0.82, 1.22]) + independent SUMO seed
  - Fair incumbent seeding: ALL 4 compared optimizers receive x_default (Default-RESCO)
    as their 1st Stage-1 point inside the strict N = 300 evaluation budget!

Compares 4 algorithms concurrently (4 cores) + 20-scenario stratified paired OOS validation (6 cores):
  1. S-HetMOO-Graph (39-edge road-topology Graph Laplacian prior + corrected graph TR)
  2. S-HetMOO-Box (generic discrete Legendre ablation without road graph)
  3. Pooled-S-MOO (homoscedastic ablation)
  4. Tan-GPR-KG-Fixed (errata-fixed original lineage baseline)

Run:
    python -m engineering_cases.run_ingolstadt21_v3_pilot --budget 300 --seed 5001
"""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy.stats import norm

from baselines.sota_baselines import TanGPRKGScalableBaseline
from engineering_cases.ingolstadt21_v2 import (
    extract_decision_space_and_graph,
    prepare_official_resco_v1_mirror,
)
from engineering_cases.ingolstadt21_v3 import (
    BASELINE_V3_JSON,
    Ingolstadt21V3Problem,
    load_public_origin_cohorts,
    simulate_ingolstadt21_v3_once,
)
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer


BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "results_ingolstadt21_v3_pilot"


def _load_v3_problem() -> Ingolstadt21V3Problem:
    if BASELINE_V3_JSON.exists():
        cfg = json.loads(BASELINE_V3_JSON.read_text(encoding="utf-8"))["canonical_config"]
        return Ingolstadt21V3Problem(
            tau_co2_ratio=cfg["tau_co2_ratio_do_no_harm"],
            alpha=0.05,
            demand_std=cfg["demand_std"],
            m0_major_delay=cfg["m0_major_delay"],
            l0_minor_delay=cfg["l0_minor_delay"],
            ekm0_co2_g_per_km=cfg["ekm0_co2_g_per_km"],
        )
    return Ingolstadt21V3Problem()


def _run_arm(args: Tuple[str, int, int, str]) -> Dict[str, Any]:
    arm_name, budget, seed, out_dir_str = args
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    out_dir = Path(out_dir_str)
    arm_file = out_dir / f"arm_{arm_name}_N{budget}_s{seed}.json"
    if arm_file.exists():
        print(f"[Ingolstadt21-v3] Resuming cached arm {arm_name} from {arm_file.name}", flush=True)
        return json.loads(arm_file.read_text(encoding="utf-8"))

    prob = _load_v3_problem()
    init_incumbent = np.array([prob.x_default], dtype=int)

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
        res = SHetMOOOptimizer(prob, cfg, graph_adj=prob.graph_adj, method_name=arm_name).run(
            seed=seed, initial_designs=init_incumbent
        )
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
        res = SHetMOOOptimizer(prob, cfg, graph_adj=None, method_name=arm_name).run(
            seed=seed, initial_designs=init_incumbent
        )
        rec_x = np.unique(res.recommended_x, axis=0)
        meta_extra = {
            "avg_decision_ms": round(res.avg_decision_ms, 2),
            "calibrated_q": round(res.calibrated_q, 4),
            "rho3": round(res.shrinkage_rho3, 4),
            "s2_rep": res.n_stage2_rep,
            "active_dims": res.active_dims,
        }
        total_evals = res.total_evals
    elif arm_name == "Pooled-S-MOO":
        cfg = SHetMOOConfig(total_budget=budget, use_heteroscedastic=False, use_structural_skeleton=True)
        res = SHetMOOOptimizer(prob, cfg, graph_adj=prob.graph_adj, method_name=arm_name).run(
            seed=seed, initial_designs=init_incumbent
        )
        rec_x = np.unique(res.recommended_x, axis=0)
        meta_extra = {
            "avg_decision_ms": round(res.avg_decision_ms, 2),
            "calibrated_q": round(res.calibrated_q, 4),
            "rho3": round(res.shrinkage_rho3, 4),
            "s2_rep": res.n_stage2_rep,
        }
        total_evals = res.total_evals
    elif arm_name == "Tan-GPR-KG-Fixed":
        res_t = TanGPRKGScalableBaseline(prob, total_budget=budget).run(  # type: ignore[arg-type]
            seed=seed, initial_designs=init_incumbent
        )
        rec_x = np.unique(res_t.recommended_x, axis=0)
        meta_extra = {"avg_decision_ms": round(res_t.avg_decision_ms, 2)}
        total_evals = res_t.total_evals
    else:
        raise ValueError(f"Unknown arm: {arm_name}")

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
    print(
        f"[Ingolstadt21-v3] Finished arm {arm_name} ({total_evals} evals, {len(rec_x)} rec pts, "
        f"s2_rep={meta_extra.get('s2_rep')}, {payload['wall_sec']/60:.1f}m)",
        flush=True,
    )
    return payload


def _eval_oos_one(args: Tuple[int, List[int], int, float, float, float, float]) -> Tuple[int, List[float]]:
    design_id, x_list, sumo_seed, scale, m0, l0, ekm0 = args
    net_p, rou_p, _ = prepare_official_resco_v1_mirror()
    var_map, _, _, _, _ = extract_decision_space_and_graph(net_p)
    maj_o, trip_o = load_public_origin_cohorts(rou_p, top_k_major=8)
    m = simulate_ingolstadt21_v3_once(
        net_p, rou_p, var_map, maj_o, trip_o, np.asarray(x_list, dtype=int), seed=sumo_seed, demand_scale=scale
    )
    return design_id, [m["major_delay"] / m0, m["minor_delay"] / l0, m["co2_g_per_km"] / ekm0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--budget", type=int, default=300)
    parser.add_argument("--seed", type=int, default=5001)
    parser.add_argument("--n-oos", type=int, default=20, help="Stratified paired OOS scenarios per design")
    parser.add_argument("--arms", nargs="+", default=["S-HetMOO-Graph", "S-HetMOO-Box", "Pooled-S-MOO", "Tan-GPR-KG-Fixed"])
    parser.add_argument("--out-dir", type=str, default=str(OUT_DIR))
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    prob = _load_v3_problem()
    print(
        f"[Ingolstadt21-v3 Pilot] d={prob.dim}, N={args.budget}, seed={args.seed}, "
        f"tau={prob.tau_e:.4f}, M0={prob.m0:.1f}s, L0={prob.l0:.1f}s, E_km0={prob.ekm0:.1f}g/km",
        flush=True,
    )

    # Phase A: Run all optimization arms concurrently (1 core per arm -> 4 cores)
    arm_jobs = [(arm, args.budget, args.seed, str(out_dir)) for arm in args.arms]
    with ProcessPoolExecutor(max_workers=min(len(arm_jobs), 4)) as pool:
        arm_results = list(pool.map(_run_arm, arm_jobs))

    # Phase B: Stratified paired OOS validation (exact quantile stratification -> zero scale-mean bias!)
    oos_rng = np.random.default_rng(999001)
    probs = (np.arange(args.n_oos) + 0.5) / args.n_oos
    scales = np.clip(norm.ppf(probs, loc=1.0, scale=prob.demand_std), 0.82, 1.22)
    oos_scenarios = [(int(oos_rng.integers(10_000, 1_000_000_000)), float(sc)) for sc in scales]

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
        (did, design_list[did], s_seed, sc, prob.m0, prob.l0, prob.ekm0)
        for did in range(len(design_list))
        for (s_seed, sc) in oos_scenarios
    ]
    print(
        f"[Ingolstadt21-v3 OOS] Evaluating {len(design_list)} unique designs x {args.n_oos} stratified scenarios "
        f"= {len(oos_jobs)} parallel SUMO runs (6 cores)...",
        flush=True,
    )
    t_oos0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=min(os.cpu_count() or 4, 6)) as pool:
        oos_raw = list(pool.map(_eval_oos_one, oos_jobs))
    print(f"[Ingolstadt21-v3 OOS] Finished {len(oos_raw)} OOS sims in {(time.perf_counter()-t_oos0)/60:.1f}m.", flush=True)

    per_design: Dict[int, List[List[float]]] = {i: [] for i in range(len(design_list))}
    for did, y_vec in oos_raw:
        per_design[did].append(y_vec)

    design_stats = {}
    for did, ys in per_design.items():
        arr = np.asarray(ys, dtype=float)
        design_stats[did] = {
            "f1_major_mean": float(np.mean(arr[:, 0])),
            "f2_minor_mean": float(np.mean(arr[:, 1])),
            "f3_co2km_mean": float(np.mean(arr[:, 2])),
            "f3_co2km_std": float(np.std(arr[:, 2], ddof=1)),
            "f3_co2km_q95": float(np.quantile(arr[:, 2], 0.95)),
            "viol_rate": float(np.mean(arr[:, 2] > prob.tau_e)),
        }

    ref_pt = prob.hv_ref
    summary_rows = []
    for arm_name, dids in arm_design_ids.items():
        pts_all = np.array([[design_stats[d]["f1_major_mean"], design_stats[d]["f2_minor_mean"]] for d in dids])
        viols = np.array([design_stats[d]["viol_rate"] for d in dids])
        feas_strict = viols <= 0.05 + 1e-9
        feas_10 = viols <= 0.10 + 1e-9

        hv_strict = compute_hv_2d(pts_all[feas_strict][pareto_nondominated_mask(pts_all[feas_strict])], ref_pt) if np.any(feas_strict) else 0.0
        hv_10 = compute_hv_2d(pts_all[feas_10][pareto_nondominated_mask(pts_all[feas_10])], ref_pt) if np.any(feas_10) else 0.0
        best_f1 = float(np.min(pts_all[feas_10, 0])) if np.any(feas_10) else None
        best_f2 = float(np.min(pts_all[feas_10, 1])) if np.any(feas_10) else None

        row = {
            "arm": arm_name,
            "n_rec": len(dids),
            "n_feas_strict_5pct": int(np.sum(feas_strict)),
            "n_feas_10pct": int(np.sum(feas_10)),
            "oos_hv_strict": round(hv_strict, 4),
            "oos_hv_10pct": round(hv_10, 4),
            "best_feas_major_ratio": round(best_f1, 4) if best_f1 is not None else None,
            "best_feas_minor_ratio": round(best_f2, 4) if best_f2 is not None else None,
            "cvr_strict": round(float(1.0 - np.mean(feas_strict)), 4),
            "mean_viol_rate": round(float(np.mean(viols)), 4),
            "max_viol_rate": round(float(np.max(viols)), 4),
        }
        summary_rows.append(row)
        print(
            f"  [OOS] {arm_name:18s} | n_rec={row['n_rec']:2d} | HV(<=5%)={row['oos_hv_strict']:.4f} "
            f"| HV(<=10%)={row['oos_hv_10pct']:.4f} | bestMAJ={row['best_feas_major_ratio']} "
            f"| bestMIN={row['best_feas_minor_ratio']} | meanViol={row['mean_viol_rate']:.3f}",
            flush=True,
        )

    final_out = {
        "budget": args.budget,
        "seed": args.seed,
        "n_oos": args.n_oos,
        "tau_co2_ratio": prob.tau_e,
        "canonical_M0_L0_Ekm0": [prob.m0, prob.l0, prob.ekm0],
        "arms_summary": summary_rows,
        "design_stats": design_stats,
    }
    out_json = out_dir / f"ingolstadt21_v3_pilot_summary_N{args.budget}_s{args.seed}.json"
    out_json.write_text(json.dumps(final_out, indent=2), encoding="utf-8")
    print(f"[Ingolstadt21-v3 Pilot] Saved full summary -> {out_json}", flush=True)


if __name__ == "__main__":
    main()
