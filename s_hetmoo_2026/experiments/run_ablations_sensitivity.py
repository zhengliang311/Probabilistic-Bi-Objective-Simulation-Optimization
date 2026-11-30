"""
Route A (Operations Research Upgrade):
1. Hyperparameter Sensitivity Analysis on HD-Sparse-50 & HD-Nonlin-20 (N=500, 10 seeds):
   - Default (r0=3, 19/69/12, gamma=0.72)
   - Stage-1 reps r0=2 and r0=4 (directly validating Proposition 1: Optimal r0* = 3!)
   - Budget splits (15/75/10) and (24/64/12)
   - Terminal admission threshold gamma=0.65 and gamma=0.80
2. Component-by-Component Marginal Ablation Table on HD-Nonlin-20, HD-Skewed-20 & HD-Spectral-30 (N=500, 10 seeds):
   - Full S-HetMOO (v2.3)
   - - Heteroscedasticity (Pooled-S-MOO)
   - - Adaptive Replication & Stage-3 OCBA (NoRep-NoOCBA)
   - - Conformal Tail Calibration (GaussPlugin)
   - - Structural Spectral Skeleton (Box-Only, on HD-Spectral-30)

Resumable JSONL checkpointing -> safe to interrupt/resume anytime.
Usage:
    python -u -m experiments.run_ablations_sensitivity --n-seeds 10 --workers 6
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import numpy as np

from benchmarks.synthetic_suite import build_synthetic_suite
from phase0_tan_errata.problems import compute_gd, compute_hv_2d, compute_igd, pareto_nondominated_mask
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer


SENSITIVITY_CONFIGS: Dict[str, Dict[str, Any]] = {
    # Canonical manifest key preserved for cross-revision alignment; displays as 17/73/10 (exact SHetMOOConfig defaults).
    "Default (r0=3, 19/69/12, g=0.72)": {},
    "Stage1 r0=2 (2 reps/anchor)": {"stage1_reps": 2},
    "Stage1 r0=4 (4 reps/anchor)": {"stage1_reps": 4},
    "Split 15/75/10": {"stage1_frac": 0.15, "stage3_frac": 0.10},
    "Split 24/64/12": {"stage1_frac": 0.24, "stage3_frac": 0.12},
    "Term gamma=0.65": {"terminal_pfeas_thresh": 0.65},
    "Term gamma=0.80": {"terminal_pfeas_thresh": 0.80},
}

ABLATION_CONFIGS: Dict[str, Dict[str, Any]] = {
    "Full S-HetMOO (v2.3)": {},
    "NoHet (Pooled-S-MOO)": {"use_heteroscedastic": False},
    "NoRep-NoOCBA": {"allow_adaptive_replicate": False, "use_stage3_ocba": False, "stage3_frac": 0.0},
    "NoTailCal (GaussPlugin)": {"use_tail_calibration": False},
    "NoSpectralPrior (Box)": {"use_structural_skeleton": False},
}


def _run_one(job: Tuple[str, str, str, int, int, Dict[str, Any]]) -> Dict[str, Any]:
    suite_tag, prob_name, variant_name, budget, seed, overrides = job
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"

    prob = build_synthetic_suite()[prob_name]
    _, F_pf, true_hv = prob.reference_front()
    cfg = SHetMOOConfig(total_budget=budget, **overrides)
    res = SHetMOOOptimizer(prob, cfg, method_name=variant_name).run(seed=seed)

    rec_x = np.unique(res.recommended_x, axis=0)
    means, _ = prob.true_means_and_stds(rec_x)
    margins = prob.true_chance_margin(rec_x)
    feas = margins <= 1e-12
    cvr = float(1.0 - np.mean(feas))
    max_viol = float(np.max(np.maximum(margins, 0.0)))

    if np.any(feas):
        f_feas = means[feas, :2]
        nd = pareto_nondominated_mask(f_feas)
        f_nd = f_feas[nd]
        hv = compute_hv_2d(f_nd, prob.hv_ref)
        hv_ratio = hv / max(true_hv, 1e-12)
        gd = compute_gd(f_nd, F_pf)
        igd = compute_igd(f_nd, F_pf)
    else:
        hv_ratio = 0.0
        gd = float("inf")
        igd = float("inf")

    # Independent probe set log-variance RMSE
    rng_p = np.random.default_rng(999999)
    X_probe = np.column_stack(
        [rng_p.integers(prob.x_lower[j], prob.x_upper[j] + 1, size=1000) for j in range(prob.dim)]
    )
    true_eta3 = np.log(np.maximum(prob.true_stds(X_probe)[:, 2] ** 2, 1e-12))
    pred_eta, _ = res.surrogate.predict_log_var(X_probe)
    lv3_rmse = float(np.sqrt(np.mean((pred_eta[:, 2] - true_eta3) ** 2)))

    return {
        "suite": suite_tag,
        "problem": prob_name,
        "variant": variant_name,
        "budget": budget,
        "seed": seed,
        "total_evals": int(res.total_evals),
        "n_rec": int(len(rec_x)),
        "n_feas": int(np.sum(feas)),
        "hv_ratio": round(float(hv_ratio), 6),
        "gd": round(float(gd), 6) if np.isfinite(gd) else None,
        "igd": round(float(igd), 6) if np.isfinite(igd) else None,
        "cvr": round(float(cvr), 6),
        "max_viol": round(float(max_viol), 6),
        "logvar3_rmse": round(float(lv3_rmse), 6),
        "calibrated_q": round(float(res.calibrated_q), 4),
        "shrinkage_rho3": round(float(res.shrinkage_rho3), 4),
        "wall_sec": round(float(res.wall_time_sec), 2),
    }


def summarize(jsonl_path: Path, out_dir: Path) -> None:
    recs = [json.loads(l) for l in jsonl_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    grouped: Dict[Tuple[str, str, str], List[dict]] = {}
    for r in recs:
        grouped.setdefault((r["suite"], r["problem"], r["variant"]), []).append(r)

    rows = []
    for (suite_tag, prob_name, var_name), items in sorted(grouped.items()):
        rows.append(
            {
                "suite": suite_tag,
                "problem": prob_name,
                "variant": var_name,
                "n_seeds": len(items),
                "hv_pct_mean": round(100.0 * float(np.mean([x["hv_ratio"] for x in items])), 2),
                "hv_pct_std": round(100.0 * float(np.std([x["hv_ratio"] for x in items], ddof=1 if len(items) > 1 else 0)), 2),
                "cvr_pct_mean": round(100.0 * float(np.mean([x["cvr"] for x in items])), 2),
                "max_viol_mean": round(float(np.mean([x["max_viol"] for x in items])), 5),
                "logvar3_rmse_mean": round(float(np.mean([x["logvar3_rmse"] for x in items])), 4),
                "cal_q_mean": round(float(np.mean([x["calibrated_q"] for x in items])), 3),
                "wall_sec": round(float(np.mean([x["wall_sec"] for x in items])), 1),
            }
        )

    csv_path = out_dir / "ablations_sensitivity_summary.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    for tag in ("sensitivity", "ablation"):
        print(f"\n=== {tag.upper()} SUMMARY (N=500) ===")
        for r in [x for x in rows if x["suite"] == tag]:
            print(
                f"  {r['problem']:15s} | {r['variant']:33s} | HV={r['hv_pct_mean']:6.2f}%±{r['hv_pct_std']:4.2f}% "
                f"| CVR={r['cvr_pct_mean']:5.2f}% | MaxV={r['max_viol_mean']:.4f} | lvRMSE={r['logvar3_rmse_mean']:.3f} | q={r['cal_q_mean']:.3f}"
            )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--budget", type=int, default=500)
    parser.add_argument("--n-seeds", type=int, default=10)
    parser.add_argument("--seed-start", type=int, default=2026)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument(
        "--out-dir",
        type=str,
        default=str(Path(__file__).resolve().parent / "results_ablations_sensitivity"),
    )
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "ablations_sensitivity_runs.jsonl"

    done: Set[Tuple[str, str, str, int]] = set()
    if jsonl_path.exists():
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["suite"], r["problem"], r["variant"], int(r["seed"])))

    seeds = list(range(args.seed_start, args.seed_start + args.n_seeds))
    jobs: List[Tuple[str, str, str, int, int, Dict[str, Any]]] = []

    # 1. Hyperparameter Sensitivity on HD-Sparse-50 & HD-Nonlin-20
    for prob_name in ("HD-Sparse-50", "HD-Nonlin-20"):
        for vname, ov in SENSITIVITY_CONFIGS.items():
            for s in seeds:
                if ("sensitivity", prob_name, vname, s) not in done:
                    jobs.append(("sensitivity", prob_name, vname, args.budget, s, ov))

    # 2. Component Ablations on HD-Nonlin-20, HD-Skewed-20 & HD-Spectral-30
    ablation_plan = [
        ("HD-Nonlin-20", ["Full S-HetMOO (v2.3)", "NoHet (Pooled-S-MOO)", "NoRep-NoOCBA"]),
        ("HD-Skewed-20", ["Full S-HetMOO (v2.3)", "NoHet (Pooled-S-MOO)", "NoTailCal (GaussPlugin)", "NoRep-NoOCBA"]),
        ("HD-Spectral-30", ["Full S-HetMOO (v2.3)", "NoHet (Pooled-S-MOO)", "NoSpectralPrior (Box)"]),
    ]
    for prob_name, vlist in ablation_plan:
        for vname in vlist:
            ov = ABLATION_CONFIGS[vname]
            for s in seeds:
                if ("ablation", prob_name, vname, s) not in done:
                    jobs.append(("ablation", prob_name, vname, args.budget, s, ov))

    print(f"[Ablations & Sensitivity] {len(done)} done, {len(jobs)} pending (workers={args.workers})...", flush=True)
    if jobs:
        t0 = time.perf_counter()
        completed = 0
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            futs = {pool.submit(_run_one, j): j for j in jobs}
            with open(jsonl_path, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    completed += 1
                    if completed % 15 == 0 or completed == len(jobs):
                        print(
                            f"  [{completed}/{len(jobs)}] {rec['suite']} {rec['problem']:14s} "
                            f"{rec['variant']:26s} HV={100*rec['hv_ratio']:.2f}% CVR={100*rec['cvr']:.1f}% "
                            f"({(time.perf_counter()-t0)/60:.1f}m)",
                            flush=True,
                        )
    summarize(jsonl_path, out_dir)


if __name__ == "__main__":
    main()
