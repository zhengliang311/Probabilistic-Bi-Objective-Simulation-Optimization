"""
Calibrate official 45D RESCO v1.0 `ingolstadt21` baseline (D0, Q0, E0, CO2 95th percentile)
and verify authentic congestion heteroscedasticity across 3 timing plans under random demand
scaling xi ~ TruncNormal(1.0, 0.10^2, [0.80, 1.25]) using parallel headless SUMO runs.
"""

from __future__ import annotations

import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

from engineering_cases.ingolstadt21_v2 import (
    extract_decision_space_and_graph,
    prepare_official_resco_v1_mirror,
    simulate_ingolstadt21_once,
)


OUT_JSON = Path(__file__).resolve().parent / "ingolstadt21_baseline.json"


def _run_job(args: Tuple[str, List[int], int, float]) -> Dict[str, Any]:
    plan_name, x_list, sumo_seed, scale = args
    net_p, rou_p, _ = prepare_official_resco_v1_mirror()
    var_map, _, _, _, _ = extract_decision_space_and_graph(net_p)
    t0 = time.perf_counter()
    m = simulate_ingolstadt21_once(
        net_p, rou_p, var_map, np.asarray(x_list, dtype=int), seed=sumo_seed, demand_scale=scale
    )
    m["plan"] = plan_name
    m["seed"] = sumo_seed
    m["wall_sec"] = round(time.perf_counter() - t0, 2)
    return m


def main() -> None:
    net_p, rou_p, meta = prepare_official_resco_v1_mirror()
    var_map, x_lo, x_hi, x_def, adj = extract_decision_space_and_graph(net_p)

    # 3 distinct plans to verify baseline + heteroscedasticity contrast across timing regimes
    plans = {
        "default_resco": x_def.tolist(),
        "tight_0.75x": np.clip(np.rint(0.75 * x_def), x_lo, x_hi).astype(int).tolist(),
        "wide_1.35x": np.clip(np.rint(1.35 * x_def), x_lo, x_hi).astype(int).tolist(),
    }

    rng = np.random.default_rng(20261120)
    # 12 replications for default baseline + 6 each for tight & wide = 24 parallel SUMO runs (~2 min on 6 cores)
    n_reps_map = {"default_resco": 12, "tight_0.75x": 6, "wide_1.35x": 6}
    jobs = []
    for pname, x_list in plans.items():
        for r in range(n_reps_map[pname]):
            scale = float(np.clip(rng.normal(1.0, 0.10), 0.80, 1.25))
            s_seed = int(rng.integers(10_000, 1_000_000_000))
            jobs.append((pname, x_list, s_seed, scale))

    print(f"[Ingolstadt21 Calibration] Running {len(jobs)} parallel official 45D SUMO sims (6 workers)...")
    t0 = time.perf_counter()
    workers = min(os.cpu_count() or 4, 6)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(_run_job, jobs))
    elapsed = time.perf_counter() - t0
    print(f"[Ingolstadt21 Calibration] Completed {len(results)} sims in {elapsed:.1f}s.")

    summary: Dict[str, Any] = {
        "provenance": meta,
        "dim": len(var_map),
        "n_graph_edges": int(np.sum(adj > 0) // 2),
        "demand_scale_dist": "TruncNormal(mean=1.0, std=0.10, clip=[0.80, 1.25])",
        "plans": {},
        "raw_runs": results,
    }

    for pname in plans:
        sub = [r for r in results if r["plan"] == pname]
        md = np.array([r["mean_delay"] for r in sub])
        p90 = np.array([r["p90_delay"] for r in sub])
        co2 = np.array([r["co2_kg"] for r in sub])
        unf = np.array([r["n_unfinished"] for r in sub])
        p_sum = {
            "n_reps": len(sub),
            "mean_delay_mean": round(float(md.mean()), 3),
            "mean_delay_std": round(float(md.std(ddof=1)), 3),
            "p90_delay_mean": round(float(p90.mean()), 3),
            "p90_delay_std": round(float(p90.std(ddof=1)), 3),
            "co2_kg_mean": round(float(co2.mean()), 3),
            "co2_kg_std": round(float(co2.std(ddof=1)), 3),
            "co2_kg_var": round(float(co2.var(ddof=1)), 2),
            "co2_kg_q95": round(float(np.quantile(co2, 0.95)), 3),
            "unfinished_mean": round(float(unf.mean()), 1),
        }
        summary["plans"][pname] = p_sum
        print(
            f"  {pname:15s} | delay={p_sum['mean_delay_mean']:.1f}±{p_sum['mean_delay_std']:.1f}s "
            f"| p90={p_sum['p90_delay_mean']:.1f}±{p_sum['p90_delay_std']:.1f}s "
            f"| CO2={p_sum['co2_kg_mean']:.1f}±{p_sum['co2_kg_std']:.1f}kg (q95={p_sum['co2_kg_q95']:.1f}) "
            f"| unfin={p_sum['unfinished_mean']:.0f}"
        )

    # Set canonical normalization constants D0, Q0, E0 from default_resco mean,
    # and set chance constraint threshold tau_co2_ratio = default_q95 / E0 (do-no-harm at 95% reliability!)
    d0 = summary["plans"]["default_resco"]["mean_delay_mean"]
    q0 = summary["plans"]["default_resco"]["p90_delay_mean"]
    e0 = summary["plans"]["default_resco"]["co2_kg_mean"]
    e_q95 = summary["plans"]["default_resco"]["co2_kg_q95"]
    summary["canonical_config"] = {
        "d0_mean_delay": d0,
        "q0_p90_delay": q0,
        "e0_co2_kg": e0,
        "tau_co2_ratio_do_no_harm": round(float(e_q95 / e0), 4),
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved canonical baseline to {OUT_JSON}: {summary['canonical_config']}")


if __name__ == "__main__":
    main()
