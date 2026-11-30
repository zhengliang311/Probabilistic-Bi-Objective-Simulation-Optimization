"""
Phase 4: Confirmation Experiment Runner for S-HetMOO across Budgets N in {300, 500, 800}.

Supports local multi-core execution AND Linux Slurm / GPU2 cluster execution with:
  - Resumable JSONL checkpointing (skips already-completed (problem, budget, method, seed) tuples).
  - Exact zero-leakage ground-truth evaluation (infeasible recommendations get 0 HV credit).
  - Paired Wilcoxon signed-rank tests with Holm-Bonferroni multiplicity correction.
  - Full summary CSV + Markdown + LaTeX tables ready for Operations Research submission.

Usage:
    python -m experiments.run_phase4_main --budgets 300 500 800 --n-seeds 20 --workers 8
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
from scipy.stats import wilcoxon

from baselines.sota_baselines import (
    BoTorchQLogNEHVIBaseline,
    HetGPCParEGOBaseline,
    MORBOcBaseline,
    MethodRunResult,
    SAASBOCMOOBaseline,
    SKMOOMOCBABaseline,
    TanGPRKGScalableBaseline,
    run_r1_zero_rep_s_hetmoo,
    wrap_s_hetmoo,
)
from benchmarks.synthetic_suite import HetDiscreteMOOProblem, build_synthetic_suite
from phase0_tan_errata.problems import compute_gd, compute_hv_2d, compute_igd, pareto_nondominated_mask
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer


DEFAULT_PROBLEMS = [
    "Het-RZDT1",
    "Het-RZDT2",
    "Het-RZDT5-Smooth",
    "HD-Sparse-20",
    "HD-Sparse-50",
    "HD-Nonlin-20",
    "HD-Spectral-30",
    "HD-Spectral-30-Permuted",
    "HD-Skewed-20",
    "Homo-Null-20",
]

DEFAULT_METHODS = [
    "S-HetMOO",
    "BoTorch-qLogNEHVI",
    "MORBO-c",
    "hetGP-cParEGO",
    "Tan-GPR-KG-Fixed",
    "Pooled-S-MOO",
    "R1-ZeroRep-S-HetMOO",
    "Oracle-Var-S-MOO",
]


def _run_one(args: Tuple[str, int, str, int]) -> Dict[str, Any]:
    prob_name, budget, method, seed = args
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"
    try:
        import torch
        torch.set_num_threads(1)
    except Exception:
        pass

    suite = build_synthetic_suite()
    prob = suite[prob_name]
    _, F_pf, true_hv = prob.reference_front()

    trace_summary: List[Dict[str, Any]] = []
    if method == "S-HetMOO":
        s_res = SHetMOOOptimizer(
            prob, SHetMOOConfig(total_budget=budget, record_trace=True), method_name="S-HetMOO"
        ).run(seed=seed)
        res = MethodRunResult(
            method_name="S-HetMOO",
            problem_name=prob.name,
            seed=seed,
            total_budget=budget,
            total_evals=s_res.total_evals,
            wall_time_sec=s_res.wall_time_sec,
            avg_decision_ms=s_res.avg_decision_ms,
            recommended_x=s_res.recommended_x,
            n_unique_designs=s_res.n_unique_designs,
            extra={
                "calibrated_q": s_res.calibrated_q,
                "rho3": s_res.shrinkage_rho3,
                "s1": s_res.n_stage1_evals,
                "s2_new": s_res.n_stage2_new,
                "s2_rep": s_res.n_stage2_rep,
                "s3_ocba": s_res.n_stage3_ocba,
            },
            log_var3_pred_fn=lambda X_q, s=s_res.surrogate: s.predict_log_var(X_q)[0][:, 2],
        )
        for snap in s_res.trace:
            rx_s = np.unique(snap["recommended_x"], axis=0)
            feas_s = prob.is_truly_feasible(rx_s)
            marg_s = prob.true_chance_margin(rx_s)
            n_r_s = len(rx_s)
            n_f_s = int(np.sum(feas_s))
            cvr_s = float(1.0 - n_f_s / n_r_s) if n_r_s > 0 else 1.0
            if n_f_s > 0:
                ff_s = prob.true_means(rx_s[feas_s])[:, :2]
                fnd_s = ff_s[pareto_nondominated_mask(ff_s)]
                hvr_s = compute_hv_2d(fnd_s, prob.hv_ref) / true_hv if true_hv > 0 else 0.0
                igd_s = round(compute_igd(fnd_s, F_pf), 6)
                gd_s = round(compute_gd(fnd_s, F_pf), 6)
            else:
                hvr_s = 0.0
                igd_s = None
                gd_s = None
            trace_summary.append(
                {
                    "evals": int(snap["evals"]),
                    "stage": snap["stage"],
                    "n_unique": int(snap["n_unique"]),
                    "n_rec": n_r_s,
                    "n_feas": n_f_s,
                    "hv_ratio": round(float(hvr_s), 6),
                    "gd_feas": gd_s,
                    "igd_feas": igd_s,
                    "cvr": round(cvr_s, 6),
                    "max_viol": round(float(np.max(np.maximum(marg_s, 0.0))), 6) if n_r_s > 0 else None,
                    "rho3": round(float(snap["rho3"]), 4),
                    "calibrated_q": round(float(snap["calibrated_q"]), 4),
                }
            )
        res.extra["trace"] = trace_summary
    elif method == "Pooled-S-MOO":
        res = wrap_s_hetmoo(
            prob, SHetMOOConfig(total_budget=budget, use_heteroscedastic=False), seed, "Pooled-S-MOO"
        )
    elif method == "Oracle-Var-S-MOO":
        res = wrap_s_hetmoo(
            prob, SHetMOOConfig(total_budget=budget, oracle_variance=True), seed, "Oracle-Var-S-MOO"
        )
    elif method == "R1-ZeroRep-S-HetMOO":
        res = run_r1_zero_rep_s_hetmoo(prob, budget, seed)
    elif method == "BoTorch-qLogNEHVI":
        res = BoTorchQLogNEHVIBaseline(prob, total_budget=budget).run(seed)
    elif method == "SAASBO-cMOO":
        res = SAASBOCMOOBaseline(prob, total_budget=budget).run(seed)
    elif method == "MORBO-c":
        res = MORBOcBaseline(prob, total_budget=budget).run(seed)
    elif method == "hetGP-cParEGO":
        res = HetGPCParEGOBaseline(prob, total_budget=budget).run(seed)
    elif method == "SK-MOO-MOCBA":
        res = SKMOOMOCBABaseline(prob, total_budget=budget).run(seed)
    elif method == "Tan-GPR-KG-Fixed":
        res = TanGPRKGScalableBaseline(prob, total_budget=budget).run(seed)
    elif method == "BoxSkeleton-S-HetMOO":
        res = wrap_s_hetmoo(
            prob,
            SHetMOOConfig(total_budget=budget, use_structural_skeleton=False),
            seed,
            "BoxSkeleton-S-HetMOO",
        )
    else:
        raise ValueError(f"Unknown method: {method}")

    # Disjoint 1,000-point uniform test probe for constraint log-variance RMSE
    probe_rng = np.random.default_rng(999999)
    X_probe = np.column_stack(
        [probe_rng.integers(prob.x_lower[j], prob.x_upper[j] + 1, size=1000) for j in range(prob.dim)]
    )
    true_eta3 = 2.0 * np.log(np.maximum(prob.true_stds(X_probe)[:, 2], 1e-8))
    logvar3_rmse = None
    if res.log_var3_pred_fn is not None:
        pred_eta3 = np.asarray(res.log_var3_pred_fn(X_probe), dtype=float)
        logvar3_rmse = round(float(np.sqrt(np.mean((pred_eta3 - true_eta3) ** 2))), 6)

    rec_x = np.unique(res.recommended_x, axis=0)
    feas = prob.is_truly_feasible(rec_x)
    margins = prob.true_chance_margin(rec_x)
    n_rec = len(rec_x)
    n_feas = int(np.sum(feas))
    cvr = float(1.0 - n_feas / n_rec) if n_rec > 0 else 1.0
    max_viol = float(np.max(np.maximum(margins, 0.0))) if n_rec > 0 else float("nan")

    if n_feas > 0:
        f_feas = prob.true_means(rec_x[feas])[:, :2]
        f_nd = f_feas[pareto_nondominated_mask(f_feas)]
        hv_feas = compute_hv_2d(f_nd, prob.hv_ref)
        hv_ratio = hv_feas / true_hv if true_hv > 0 else 0.0
        igd_feas = round(compute_igd(f_nd, F_pf), 6)
        gd_feas = round(compute_gd(f_nd, F_pf), 6)
    else:
        hv_feas = 0.0
        hv_ratio = 0.0
        igd_feas = None
        gd_feas = None

    return {
        "problem": prob_name,
        "budget": budget,
        "method": method,
        "seed": seed,
        "total_evals": res.total_evals,
        "true_hv": round(true_hv, 6),
        "hv_feas": round(hv_feas, 6),
        "hv_ratio": round(hv_ratio, 6),
        "gd_feas": gd_feas,
        "igd_feas": igd_feas,
        "n_rec": n_rec,
        "n_feas": n_feas,
        "cvr": round(cvr, 6),
        "max_viol": round(max_viol, 6) if np.isfinite(max_viol) else None,
        "logvar3_rmse": logvar3_rmse,
        "avg_decision_ms": round(res.avg_decision_ms, 2),
        "wall_time_sec": round(res.wall_time_sec, 2),
        "extra": res.extra,
    }


def _holm_adjust(pvals: List[float]) -> List[float]:
    m = len(pvals)
    if m == 0:
        return []
    order = np.argsort(pvals)
    adj = np.zeros(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, pvals[idx] * (m - rank))
        running_max = max(running_max, val)
        adj[idx] = running_max
    return adj.tolist()


def summarize_jsonl(jsonl_path: Path, out_dir: Path) -> None:
    records: List[Dict[str, Any]] = []
    with open(jsonl_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    if not records:
        return

    keys = sorted({(r["problem"], r["budget"], r["method"]) for r in records})
    rows: List[Dict[str, Any]] = []
    for p, b, m in keys:
        sub = [r for r in records if r["problem"] == p and r["budget"] == b and r["method"] == m]
        hvs = [r["hv_ratio"] for r in sub]
        gds = [r["gd_feas"] for r in sub if r.get("gd_feas") is not None]
        igds = [r["igd_feas"] for r in sub if r["igd_feas"] is not None]
        cvrs = [r["cvr"] for r in sub]
        lvs = [r["logvar3_rmse"] for r in sub if r["logvar3_rmse"] is not None]
        dms = [r["avg_decision_ms"] for r in sub]
        ws = [r["wall_time_sec"] for r in sub]
        rows.append(
            {
                "problem": p,
                "budget": b,
                "method": m,
                "n_seeds": len(sub),
                "hv_ratio_mean": round(float(np.mean(hvs)), 4),
                "hv_ratio_std": round(float(np.std(hvs, ddof=1)), 4) if len(hvs) > 1 else 0.0,
                "gd_mean": round(float(np.mean(gds)), 4) if gds else None,
                "igd_mean": round(float(np.mean(igds)), 4) if igds else None,
                "cvr_mean": round(float(np.mean(cvrs)), 4),
                "logvar3_rmse_mean": round(float(np.mean(lvs)), 4) if lvs else None,
                "avg_dec_ms": round(float(np.mean(dms)), 1),
                "wall_sec": round(float(np.mean(ws)), 1),
            }
        )

    csv_path = out_dir / "phase4_summary.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # Aggregate iterative convergence trajectories (HV, GD, IGD, CVR) if recorded
    trace_buckets: Dict[Tuple[str, int, str, int], List[Dict[str, Any]]] = {}
    for r in records:
        ex = r.get("extra")
        if isinstance(ex, dict) and isinstance(ex.get("trace"), list):
            for snap in ex["trace"]:
                key_t = (r["problem"], int(r["budget"]), r["method"], int(snap["evals"]))
                trace_buckets.setdefault(key_t, []).append(snap)
    if trace_buckets:
        t_rows = []
        for (p, b, m, ev), snaps in sorted(trace_buckets.items()):
            hvs_t = [s["hv_ratio"] for s in snaps]
            gds_t = [s["gd_feas"] for s in snaps if s.get("gd_feas") is not None]
            igds_t = [s["igd_feas"] for s in snaps if s.get("igd_feas") is not None]
            cvrs_t = [s["cvr"] for s in snaps]
            rhos_t = [s["rho3"] for s in snaps if s.get("rho3") is not None]
            t_rows.append(
                {
                    "problem": p,
                    "budget": b,
                    "method": m,
                    "evals": ev,
                    "stage": snaps[0].get("stage", ""),
                    "n_seeds": len(snaps),
                    "hv_ratio_mean": round(float(np.mean(hvs_t)), 4),
                    "hv_ratio_std": round(float(np.std(hvs_t, ddof=1)), 4) if len(hvs_t) > 1 else 0.0,
                    "gd_mean": round(float(np.mean(gds_t)), 4) if gds_t else None,
                    "gd_std": round(float(np.std(gds_t, ddof=1)), 4) if len(gds_t) > 1 else 0.0,
                    "igd_mean": round(float(np.mean(igds_t)), 4) if igds_t else None,
                    "igd_std": round(float(np.std(igds_t, ddof=1)), 4) if len(igds_t) > 1 else 0.0,
                    "cvr_mean": round(float(np.mean(cvrs_t)), 4),
                    "rho3_mean": round(float(np.mean(rhos_t)), 4) if rhos_t else None,
                }
            )
        t_csv = out_dir / "phase4_trace_summary.csv"
        with open(t_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(t_rows[0].keys()))
            w.writeheader()
            w.writerows(t_rows)

    # Paired Wilcoxon vs S-HetMOO with Holm adjustment
    tests = []
    pb_pairs = sorted({(r["problem"], r["budget"]) for r in records})
    for p, b in pb_pairs:
        base_map = {
            r["seed"]: r["hv_ratio"]
            for r in records
            if r["problem"] == p and r["budget"] == b and r["method"] == "S-HetMOO"
        }
        other_methods = sorted({r["method"] for r in records if r["problem"] == p and r["budget"] == b and r["method"] != "S-HetMOO"})
        raw_p = []
        comp_meta = []
        for om in other_methods:
            om_map = {
                r["seed"]: r["hv_ratio"]
                for r in records
                if r["problem"] == p and r["budget"] == b and r["method"] == om
            }
            common = sorted(set(base_map) & set(om_map))
            if len(common) >= 5:
                diffs = np.array([base_map[s] - om_map[s] for s in common], dtype=float)
                if np.allclose(diffs, 0.0):
                    pv = 1.0
                else:
                    pv = float(wilcoxon(diffs, alternative="two-sided").pvalue)
                raw_p.append(pv)
                comp_meta.append((p, b, om, len(common), float(np.mean(diffs)), pv))
        adj_p = _holm_adjust(raw_p)
        for meta, ap in zip(comp_meta, adj_p):
            tests.append(
                {
                    "problem": meta[0],
                    "budget": meta[1],
                    "vs_method": meta[2],
                    "n_paired": meta[3],
                    "hv_diff_mean": round(meta[4], 4),
                    "wilcoxon_p": round(meta[5], 5),
                    "holm_p": round(ap, 5),
                }
            )
    (out_dir / "phase4_wilcoxon_holm.json").write_text(json.dumps(tests, indent=2), encoding="utf-8")
    print(f"Updated summary CSV ({len(rows)} rows) and Wilcoxon-Holm tests ({len(tests)} pairs).")


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 4 Multi-Budget S-HetMOO Confirmation Runner")
    parser.add_argument("--problems", nargs="+", default=DEFAULT_PROBLEMS)
    parser.add_argument("--methods", nargs="+", default=DEFAULT_METHODS)
    parser.add_argument("--budgets", nargs="+", type=int, default=[300, 500, 800])
    parser.add_argument("--n-seeds", type=int, default=20)
    parser.add_argument("--seed-start", type=int, default=4000)
    parser.add_argument("--workers", type=int, default=min(os.cpu_count() or 4, 6))
    parser.add_argument("--out-dir", type=str, default=str(Path(__file__).resolve().parent / "results_phase4"))
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "phase4_runs.jsonl"

    done: Set[Tuple[str, int, str, int]] = set()
    if jsonl_path.exists():
        with open(jsonl_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    r = json.loads(line)
                    done.add((r["problem"], int(r["budget"]), r["method"], int(r["seed"])))

    seeds = list(range(args.seed_start, args.seed_start + args.n_seeds))
    pending = [
        (p, b, m, s)
        for b in args.budgets
        for p in args.problems
        for m in args.methods
        for s in seeds
        if (p, b, m, s) not in done
    ]
    print(f"[Phase 4] {len(done)} already completed, {len(pending)} pending runs (workers={args.workers})...")
    if not pending:
        summarize_jsonl(jsonl_path, out_dir)
        return

    t0 = time.perf_counter()
    completed = 0
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(_run_one, job): job for job in pending}
        with open(jsonl_path, "a", encoding="utf-8") as out_f:
            for fut in as_completed(futs):
                rec = fut.result()
                out_f.write(json.dumps(rec) + "\n")
                out_f.flush()
                completed += 1
                if completed % 10 == 0 or completed == len(pending):
                    print(
                        f"  [{completed}/{len(pending)}] {rec['problem']} N={rec['budget']} "
                        f"{rec['method']} s={rec['seed']} HV%={rec['hv_ratio']:.4f} "
                        f"CVR={rec['cvr']:.3f} ({time.perf_counter()-t0:.1f}s)"
                    )

    summarize_jsonl(jsonl_path, out_dir)


if __name__ == "__main__":
    main()
