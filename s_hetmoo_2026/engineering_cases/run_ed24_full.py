"""
Step B: Full 10-Seed SOTA Benchmark on ED-Staff-24 (24-Hour Cyclic Emergency Department DES).

Compares ALL 7 SOTA & ablation methods across 10 independent seeds at N = 300 (and optionally N = 500),
with paired 200-day independent OOS validation (exact CRN across all methods per seed!) and
paired Wilcoxon signed-rank + Holm-Bonferroni statistical significance testing:
  1. S-HetMOO (default terminal_pfeas_thresh=0.72)
  2. S-HetMOO-Safe (tight terminal_pfeas_thresh=0.82 -> checks HV-vs-CVR sensitivity)
  3. BoTorch-qLogNEHVI (real BoTorch SingleTaskGP + qLogNEHVI)
  4. MORBO-c (multi-trust-region local BoTorch GPs)
  5. hetGP-cParEGO (uncompressed full-d heteroscedastic GP + cParEGO)
  6. Pooled-S-MOO (homoscedastic ablation)
  7. GaussPlugin-S-HetMOO (no non-Gaussian tail calibration ablation)
  8. Tan-GPR-KG-Fixed (errata-fixed original lineage baseline)

Resumable JSONL checkpointing -> safe to interrupt/resume anytime.
Usage:
    python -u -m engineering_cases.run_ed24_full --budgets 300 --n-seeds 10 --workers 3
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
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer


DEFAULT_METHODS = [
    "S-HetMOO",
    "S-HetMOO-Safe",
    "BoTorch-qLogNEHVI",
    "MORBO-c",
    "hetGP-cParEGO",
    "Pooled-S-MOO",
    "GaussPlugin-S-HetMOO",
    "Tan-GPR-KG-Fixed",
]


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


def _run_one(job: Tuple[int, str, int, int]) -> Dict[str, Any]:
    budget, method, seed, n_oos = job
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"
    try:
        import torch
        torch.set_num_threads(1)
    except Exception:
        pass

    prob = EDStaffing24Problem(tau_p90_wait_hr=0.75, alpha=0.05)

    if method == "S-HetMOO":
        # Compact zero-leakage milestone checkpoints for iterative OOS HV/CVR curve analysis
        ckpts = tuple(sorted({int(round(budget * f)) for f in (0.35, 0.55, 0.75, 0.90)}))
        s_res = SHetMOOOptimizer(
            prob,
            SHetMOOConfig(total_budget=budget, record_trace=True, trace_checkpoints=ckpts),
            method_name="S-HetMOO",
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
        )
        # Paired CRN OOS evaluation of each milestone snapshot (exact same OOS seed!)
        trace_oos: List[Dict[str, Any]] = []
        for snap in s_res.trace:
            rx_s = np.unique(snap["recommended_x"], axis=0)
            f12_s, viol_s, _ = prob.evaluate_oos(rx_s, n_oos=n_oos, seed=880000 + seed)
            fs_s = viol_s <= prob.alpha + 1e-9
            hv_s = (
                compute_hv_2d(f12_s[fs_s][pareto_nondominated_mask(f12_s[fs_s])], prob.hv_ref)
                if np.any(fs_s)
                else 0.0
            )
            trace_oos.append(
                {
                    "evals": int(snap["evals"]),
                    "stage": snap["stage"],
                    "n_rec": int(len(rx_s)),
                    "n_feas_strict": int(np.sum(fs_s)),
                    "oos_hv_strict": round(float(hv_s), 6),
                    "oos_cvr_strict": round(float(1.0 - np.mean(fs_s)), 6),
                    "oos_mean_viol": round(float(np.mean(viol_s)), 6),
                    "rho3": round(float(snap["rho3"]), 4),
                    "calibrated_q": round(float(snap["calibrated_q"]), 4),
                }
            )
        res.extra["trace"] = trace_oos
    elif method == "S-HetMOO-Safe":
        res = wrap_s_hetmoo(
            prob,
            SHetMOOConfig(total_budget=budget, terminal_pfeas_thresh=0.82),
            seed,
            "S-HetMOO-Safe",
        )
    elif method == "Pooled-S-MOO":
        res = wrap_s_hetmoo(
            prob, SHetMOOConfig(total_budget=budget, use_heteroscedastic=False), seed, "Pooled-S-MOO"
        )
    elif method == "GaussPlugin-S-HetMOO":
        res = wrap_s_hetmoo(
            prob, SHetMOOConfig(total_budget=budget, use_tail_calibration=False), seed, "GaussPlugin-S-HetMOO"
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
    else:
        raise ValueError(f"Unknown method: {method}")

    rec_x = np.unique(res.recommended_x, axis=0)
    # Paired CRN 200-day OOS validation (exact same OOS seed for all methods on this replication seed!)
    oos_started = time.perf_counter()
    f12_oos, viol_oos, q95_oos = prob.evaluate_oos(rec_x, n_oos=n_oos, seed=880000 + seed)
    # Two transparent feasibility bars: strict (viol <= 0.05) and binomial-SE-tolerant (viol <= 0.065)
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
        "problem": "ED-Staff-24",
        "budget": budget,
        "method": method,
        "seed": seed,
        "n_oos": n_oos,
        "oos_evals": int(n_oos * len(rec_x)),
        "total_physical_evals": int(res.total_evals + n_oos * len(rec_x)),
        "oos_wall_sec": round(time.perf_counter() - oos_started, 4),
        "recommended_x": rec_x.tolist(),
        "oos_f12": f12_oos.tolist(),
        "oos_viol_probs": viol_oos.tolist(),
        "all_rec_feasible_strict": bool(np.all(feas_strict)),
        "total_evals": res.total_evals,
        "n_rec": int(len(rec_x)),
        "n_feas_tol": int(np.sum(feas_tol)),
        "n_feas_strict": int(np.sum(feas_strict)),
        "oos_hv_tol": round(float(hv_tol), 6),
        "oos_hv_strict": round(float(hv_strict), 6),
        "oos_cvr_tol": round(float(1.0 - np.mean(feas_tol)), 6),
        "oos_cvr_strict": round(float(1.0 - np.mean(feas_strict)), 6),
        "oos_mean_viol": round(float(np.mean(viol_oos)), 6),
        "oos_max_viol": round(float(np.max(viol_oos)), 6),
        "avg_decision_ms": round(float(res.avg_decision_ms), 2),
        "wall_time_sec": round(float(res.wall_time_sec), 2),
        "extra": res.extra,
    }


def summarize_jsonl(jsonl_path: Path, out_dir: Path) -> None:
    recs: List[Dict[str, Any]] = []
    with open(jsonl_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    if not recs:
        return

    grouped: Dict[Tuple[int, str], List[Dict[str, Any]]] = {}
    for r in recs:
        grouped.setdefault((int(r["budget"]), r["method"]), []).append(r)

    rows = []
    for (b, m), items in sorted(grouped.items()):
        hv_t = np.array([x["oos_hv_tol"] for x in items])
        hv_s = np.array([x["oos_hv_strict"] for x in items])
        cvr_t = np.array([x["oos_cvr_tol"] for x in items])
        cvr_s = np.array([x["oos_cvr_strict"] for x in items])
        mviol = np.array([x["oos_mean_viol"] for x in items])
        maxv = np.array([x["oos_max_viol"] for x in items])
        wall = np.array([x["wall_time_sec"] for x in items])
        qs = [x["extra"].get("calibrated_q") for x in items if isinstance(x.get("extra"), dict) and x["extra"].get("calibrated_q") is not None]
        rhos = [x["extra"].get("rho3") for x in items if isinstance(x.get("extra"), dict) and x["extra"].get("rho3") is not None]
        rows.append(
            {
                "budget": b,
                "method": m,
                "n_seeds": len(items),
                "oos_hv_tol_mean": round(float(np.mean(hv_t)), 4),
                "oos_hv_tol_std": round(float(np.std(hv_t, ddof=1)) if len(items) > 1 else 0.0, 4),
                "oos_hv_strict_mean": round(float(np.mean(hv_s)), 4),
                "oos_hv_strict_std": round(float(np.std(hv_s, ddof=1)) if len(items)>1 else 0.0, 6),
                "oos_cvr_strict_mean": round(float(np.mean(cvr_s)), 4),
                "all_rec_feasible_strict_rate": float(np.mean([x["n_feas_strict"] == x["n_rec"] for x in items])),
                "n_rec_mean": float(np.mean([x["n_rec"] for x in items])),
                "oos_evals_mean": float(np.mean([x["n_oos"] * x["n_rec"] for x in items])),
                "oos_cvr_tol_mean": round(float(np.mean(cvr_t)), 4),
                "oos_mean_viol": round(float(np.mean(mviol)), 4),
                "mean_run_max_viol_prob": round(float(np.mean(maxv)), 4),
                "worst_run_max_viol_prob": round(float(np.max(maxv)), 4),
                "cal_q_mean": round(float(np.mean(qs)), 3) if qs else "",
                "rho3_mean": round(float(np.mean(rhos)), 3) if rhos else "",
                "wall_sec": round(float(np.mean(wall)), 2),
            }
        )

    csv_path = out_dir / "ed24_full_summary.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    trace_buckets: Dict[Tuple[int, str, int], List[Dict[str, Any]]] = {}
    for r in recs:
        ex = r.get("extra")
        if isinstance(ex, dict) and isinstance(ex.get("trace"), list):
            for snap in ex["trace"]:
                trace_buckets.setdefault((int(r["budget"]), r["method"], int(snap["evals"])), []).append(snap)
    if trace_buckets:
        t_rows = []
        for (b, m, ev), snaps in sorted(trace_buckets.items()):
            hvs_t = [s["oos_hv_strict"] for s in snaps]
            cvrs_t = [s["oos_cvr_strict"] for s in snaps]
            mvs_t = [s["oos_mean_viol"] for s in snaps]
            t_rows.append(
                {
                    "budget": b,
                    "method": m,
                    "evals": ev,
                    "stage": snaps[0].get("stage", ""),
                    "n_seeds": len(snaps),
                    "oos_hv_strict_mean": round(float(np.mean(hvs_t)), 5),
                    "oos_hv_strict_std": round(float(np.std(hvs_t, ddof=1)), 5) if len(hvs_t) > 1 else 0.0,
                    "oos_cvr_strict_mean": round(float(np.mean(cvrs_t)), 4),
                    "oos_mean_viol": round(float(np.mean(mvs_t)), 4),
                }
            )
        with open(out_dir / "ed24_trace_summary.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(t_rows[0].keys()))
            w.writeheader()
            w.writerows(t_rows)

    # Paired Wilcoxon + Holm-Bonferroni for S-HetMOO and S-HetMOO-Safe vs every other baseline
    tests = []
    budgets = sorted({int(r["budget"]) for r in recs})
    for anchor in ["S-HetMOO", "S-HetMOO-Safe"]:
        for b in budgets:
            base = {int(r["seed"]): r["oos_hv_strict"] for r in grouped.get((b, anchor), [])}
            if len(base) < 5:
                continue
            raw_p, meta = [], []
            present_methods = sorted({r["method"] for r in recs if int(r["budget"]) == b and r["method"] != anchor})
            for m in present_methods:
                other = {int(r["seed"]): r["oos_hv_strict"] for r in grouped.get((b, m), [])}
                common = sorted(set(base.keys()) & set(other.keys()))
                if len(common) < 5:
                    continue
                diffs = np.array([base[s] - other[s] for s in common])
                wins = int(np.sum(diffs > 1e-6))
                if np.all(np.abs(diffs) < 1e-12):
                    pval = 1.0
                else:
                    _, pval = wilcoxon(diffs, alternative="two-sided", zero_method="wilcox")
                raw_p.append(float(pval))
                meta.append((anchor, b, m, len(common), wins, float(np.mean(diffs)), float(pval)))
            adj_p = _holm_adjust(raw_p)
            for mt, ap in zip(meta, adj_p):
                tests.append(
                    {
                        "endpoint": "oos_hv_strict",
                        "anchor": mt[0],
                        "budget": mt[1],
                        "vs_method": mt[2],
                        "n_paired": mt[3],
                        "wins": mt[4],
                        "hv_diff_mean": round(mt[5], 4),
                        "wilcoxon_p": round(mt[6], 5),
                        "holm_p": round(ap, 5),
                    }
                )
    (out_dir / "ed24_wilcoxon_holm.json").write_text(json.dumps(tests, indent=2), encoding="utf-8")

    print("\n=== ED-Staff-24 Full SOTA Summary ===")
    for r in rows:
        print(
            f"  N={r['budget']:3d} | {r['method']:21s} | HV(tol)={r['oos_hv_tol_mean']:.4f}±{r['oos_hv_tol_std']:.4f} "
            f"| HV(5%)={r['oos_hv_strict_mean']:.4f} | CVR={r['oos_cvr_tol_mean']:.3f} "
            f"| mViol={r['oos_mean_viol']:.3f} | wall={r['wall_sec']:.1f}s"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--budgets", nargs="+", type=int, default=[300])
    parser.add_argument("--n-seeds", type=int, default=10)
    parser.add_argument("--seed-start", type=int, default=6001)
    parser.add_argument("--n-oos", type=int, default=200)
    parser.add_argument("--methods", nargs="+", default=DEFAULT_METHODS)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--out-dir", type=str, default=str(Path(__file__).resolve().parent / "results_ed24_full"))
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "ed24_runs.jsonl"

    done: Set[Tuple[int, str, int]] = set()
    if jsonl_path.exists():
        with open(jsonl_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    r = json.loads(line)
                    done.add((int(r["budget"]), r["method"], int(r["seed"])))

    seeds = list(range(args.seed_start, args.seed_start + args.n_seeds))
    pending = [
        (b, m, s, args.n_oos)
        for b in args.budgets
        for m in args.methods
        for s in seeds
        if (b, m, s) not in done
    ]
    print(f"[ED-Staff-24 Full] {len(done)} done, {len(pending)} pending (workers={args.workers})...", flush=True)
    if pending:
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
                    if completed % 8 == 0 or completed == len(pending):
                        print(
                            f"  [{completed}/{len(pending)}] N={rec['budget']} {rec['method']:20s} "
                            f"s={rec['seed']} HV={rec['oos_hv_tol']:.4f} CVR={rec['oos_cvr_tol']:.3f} "
                            f"({(time.perf_counter()-t0)/60:.1f}m)",
                            flush=True,
                        )
    summarize_jsonl(jsonl_path, out_dir)


if __name__ == "__main__":
    main()
