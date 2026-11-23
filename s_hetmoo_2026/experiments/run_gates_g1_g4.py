"""
Phase 2: Hard Causal Go/No-Go Gate Evaluation Suite (Gates G1, G2, G3, G4).

Runs 5 independent seeds at N = 500 budget across all 4 causal gates:
  - Gate G1: Pure-error micro-replication vs r=1 zero-rep (HD-Sparse-20) + null protection (Homo-Null-20).
  - Gate G2: Structured compression + trust regions vs REAL BoTorch-qLogNEHVI & Tan-GPR-KG-Fixed (HD-Sparse-50).
  - Gate G3: Adaptive Explore-Replicate + Stage-3 OCBA vs No-Rep/No-OCBA & Fixed-3 Rep (Het-RZDT2, HD-Sparse-20).
  - Gate G4: Non-Gaussian tail calibration (HD-Skewed-20) + spectral vs permuted adversarial control (HD-Spectral-30).

Strict Zero-Leakage Evaluation:
  - Every recommended design is checked against exact analytical ground-truth feasibility
    mu_3(x) + q_{1-alpha} * sigma_3(x) <= tau_e.
  - Infeasible recommendations receive ZERO credit in feasible HV and IGD.
  - Constraint log-variance RMSE is measured on a disjoint 1,000-point uniform test probe set.

Run:
    python -m experiments.run_gates_g1_g4
"""

from __future__ import annotations

import csv
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

from baselines.sota_baselines import (
    BoTorchQLogNEHVIBaseline,
    MethodRunResult,
    TanGPRKGScalableBaseline,
    run_r1_zero_rep_s_hetmoo,
    wrap_s_hetmoo,
)
from benchmarks.synthetic_suite import HetDiscreteMOOProblem, build_synthetic_suite
from phase0_tan_errata.problems import compute_hv_2d, compute_igd, pareto_nondominated_mask
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer


RESULTS_DIR = Path(__file__).resolve().parent / "results_gates"
SEEDS = [2026, 2027, 2028, 2029, 2030]  # 5 independent seeds for rapid causal gating
BUDGET = 500


def _run_fixed_rep3_s_hetmoo(problem: HetDiscreteMOOProblem, budget: int, seed: int) -> MethodRunResult:
    """Gate G3 ablation: replicates EVERY chosen design 3 times (fixed r=3 everywhere)."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    from s_hetmoo.acquisition import DiscreteTrustRegionBank, select_next_explore_or_replicate
    from s_hetmoo.skeleton import StructuralSkeleton
    from s_hetmoo.surrogate import StructuredHetSurrogate

    skel = StructuralSkeleton(
        dim=problem.dim, x_lower=problem.x_lower, x_upper=problem.x_upper, domain_type=problem.domain_type
    )
    sur = StructuredHetSurrogate(skel, alpha=problem.alpha)
    tr = DiscreteTrustRegionBank(problem.dim, problem.x_lower, problem.x_upper, n_regions=4)

    n_designs_tot = budget // 3
    m_init = max(12, int(round(0.20 * n_designs_tot)))
    anchors = skel.select_christoffel_anchors(m_init, rng)
    for x in anchors:
        for _ in range(3):
            sur.add_observation(x, problem.simulate(x, rng))
    sur.fit(rescreen=True)

    dec_times = []
    prev_hv = 0.0
    for step in range(1, n_designs_tot - m_init + 1):
        td = time.perf_counter()
        X_o = sur._X_arr
        mo, vmo, eo, veo = sur.predict_all(X_o)
        pf_o = sur.predict_chance_feasibility(mo[:, 2], vmo[:, 2], eo[:, 2], veo[:, 2], problem.tau_e)
        fh = pf_o >= 0.60
        hv_now = compute_hv_2d(mo[fh, :2], problem.hv_ref) if np.any(fh) else 0.0
        tr.update_centers_and_radii(X_o, mo, pf_o, hv_now > prev_hv + 1e-4)
        prev_hv = max(prev_hv, hv_now)
        x_next, _, _ = select_next_explore_or_replicate(
            sur, tr, problem.tau_e, problem.hv_ref, rng, allow_adaptive_replicate=False
        )
        dec_times.append(time.perf_counter() - td)
        for _ in range(3):
            if sur.total_evals < budget:
                sur.add_observation(x_next, problem.simulate(x_next, rng))
        sur.fit(rescreen=(step % 15 == 0))

    # Spend any remainder (budget % 3) on safest frontier point
    while sur.total_evals < budget:
        sur.add_observation(sur._X_arr[0], problem.simulate(sur._X_arr[0], rng))
    sur.fit(rescreen=True)

    opt_helper = SHetMOOOptimizer(problem, SHetMOOConfig(total_budget=budget))
    opt_helper.surrogate = sur
    rec_x = opt_helper._recommend_final_front(problem.tau_e)
    return MethodRunResult(
        method_name="FixedRep3-S-HetMOO",
        problem_name=problem.name,
        seed=seed,
        total_budget=budget,
        total_evals=sur.total_evals,
        wall_time_sec=time.perf_counter() - t0,
        avg_decision_ms=1000.0 * float(np.mean(dec_times)) if dec_times else 0.0,
        recommended_x=rec_x,
        n_unique_designs=len(sur.X_unique),
        extra={},
        log_var3_pred_fn=lambda X_q, s=sur: s.predict_log_var(X_q)[0][:, 2],
    )


def _dispatch_method(prob: HetDiscreteMOOProblem, method: str, budget: int, seed: int) -> MethodRunResult:
    if method == "S-HetMOO":
        return wrap_s_hetmoo(prob, SHetMOOConfig(total_budget=budget), seed, "S-HetMOO")
    if method == "Pooled-S-MOO":
        return wrap_s_hetmoo(
            prob,
            SHetMOOConfig(total_budget=budget, use_heteroscedastic=False),
            seed,
            "Pooled-S-MOO",
        )
    if method == "Oracle-Var-S-MOO":
        return wrap_s_hetmoo(
            prob,
            SHetMOOConfig(total_budget=budget, oracle_variance=True),
            seed,
            "Oracle-Var-S-MOO",
        )
    if method == "R1-ZeroRep-S-HetMOO":
        return run_r1_zero_rep_s_hetmoo(prob, budget, seed)
    if method == "NoRep-NoOCBA-S-HetMOO":
        return wrap_s_hetmoo(
            prob,
            SHetMOOConfig(
                total_budget=budget,
                allow_adaptive_replicate=False,
                use_stage3_ocba=False,
            ),
            seed,
            "NoRep-NoOCBA-S-HetMOO",
        )
    if method == "FixedRep3-S-HetMOO":
        return _run_fixed_rep3_s_hetmoo(prob, budget, seed)
    if method == "GaussPlugin-S-HetMOO":
        return wrap_s_hetmoo(
            prob,
            SHetMOOConfig(total_budget=budget, use_tail_calibration=False),
            seed,
            "GaussPlugin-S-HetMOO",
        )
    if method == "BoxSkeleton-S-HetMOO":
        return wrap_s_hetmoo(
            prob,
            SHetMOOConfig(total_budget=budget, use_structural_skeleton=False),
            seed,
            "BoxSkeleton-S-HetMOO",
        )
    if method == "BoTorch-qLogNEHVI":
        return BoTorchQLogNEHVIBaseline(prob, total_budget=budget).run(seed)
    if method == "Tan-GPR-KG-Fixed":
        return TanGPRKGScalableBaseline(prob, total_budget=budget).run(seed)
    raise ValueError(f"Unknown method: {method}")


def _evaluate_run(args: Tuple[str, str, str, int]) -> Dict[str, Any]:
    gate_id, prob_name, method, seed = args
    suite = build_synthetic_suite()
    prob = suite[prob_name]
    _, F_pf, true_hv = prob.reference_front()

    res = _dispatch_method(prob, method, BUDGET, seed)

    # Disjoint uniform probe set (1,000 integer designs) for constraint log-variance RMSE
    probe_rng = np.random.default_rng(999999)
    X_probe = np.column_stack(
        [probe_rng.integers(prob.x_lower[j], prob.x_upper[j] + 1, size=1000) for j in range(prob.dim)]
    )
    true_eta3 = 2.0 * np.log(np.maximum(prob.true_stds(X_probe)[:, 2], 1e-8))
    if res.log_var3_pred_fn is not None:
        pred_eta3 = np.asarray(res.log_var3_pred_fn(X_probe), dtype=float)
        logvar3_rmse = float(np.sqrt(np.mean((pred_eta3 - true_eta3) ** 2)))
    else:
        logvar3_rmse = float("nan")

    # Strict ground-truth feasibility & HV evaluation
    rec_x = np.unique(res.recommended_x, axis=0)
    feas = prob.is_truly_feasible(rec_x)
    margins = prob.true_chance_margin(rec_x)
    n_rec = len(rec_x)
    n_feas = int(np.sum(feas))
    cvr = float(1.0 - n_feas / n_rec) if n_rec > 0 else 1.0
    max_viol = float(np.max(np.maximum(margins, 0.0))) if n_rec > 0 else float("nan")

    if n_feas > 0:
        f_feas = prob.true_means(rec_x[feas])[:, :2]
        nd = pareto_nondominated_mask(f_feas)
        f_nd = f_feas[nd]
        hv_feas = compute_hv_2d(f_nd, prob.hv_ref)
        hv_ratio = hv_feas / true_hv if true_hv > 0 else 0.0
        igd_feas = compute_igd(f_nd, F_pf)
    else:
        hv_feas = 0.0
        hv_ratio = 0.0
        igd_feas = float("nan")

    return {
        "gate": gate_id,
        "problem": prob_name,
        "method": method,
        "seed": seed,
        "total_evals": res.total_evals,
        "true_hv": round(true_hv, 6),
        "hv_feas": round(hv_feas, 6),
        "hv_ratio": round(hv_ratio, 6),
        "igd_feas": round(igd_feas, 6) if np.isfinite(igd_feas) else None,
        "n_rec": n_rec,
        "n_feas": n_feas,
        "cvr": round(cvr, 6),
        "max_viol": round(max_viol, 6),
        "logvar3_rmse": round(logvar3_rmse, 6) if np.isfinite(logvar3_rmse) else None,
        "avg_decision_ms": round(res.avg_decision_ms, 2),
        "wall_time_sec": round(res.wall_time_sec, 2),
        "extra": res.extra,
    }


def _mean_std(vals: List[Any]) -> Tuple[float, float]:
    arr = np.asarray([v for v in vals if v is not None and np.isfinite(v)], dtype=float)
    if len(arr) == 0:
        return float("nan"), float("nan")
    return float(np.mean(arr)), float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    # Build deduplicated (gate, problem, method) evaluation matrix
    gate_specs: List[Tuple[str, str, str]] = [
        # Gate G1: Pure-error micro-rep vs r=1 zero-rep + homoscedastic null protection
        ("G1", "HD-Sparse-20", "S-HetMOO"),
        ("G1", "HD-Sparse-20", "R1-ZeroRep-S-HetMOO"),
        ("G1", "HD-Sparse-20", "Pooled-S-MOO"),
        ("G1", "Homo-Null-20", "S-HetMOO"),
        ("G1", "Homo-Null-20", "Pooled-S-MOO"),
        # Gate G2: High-dim compression + TR vs REAL BoTorch qLogNEHVI & Tan-GPR-KG-Fixed (d=50!)
        ("G2", "HD-Sparse-50", "S-HetMOO"),
        ("G2", "HD-Sparse-50", "BoTorch-qLogNEHVI"),
        ("G2", "HD-Sparse-50", "Tan-GPR-KG-Fixed"),
        ("G2", "HD-Sparse-50", "Oracle-Var-S-MOO"),
        # Gate G3: Adaptive Explore-Replicate + Stage-3 OCBA vs NoRep-NoOCBA & FixedRep3
        ("G3", "Het-RZDT2", "S-HetMOO"),
        ("G3", "Het-RZDT2", "NoRep-NoOCBA-S-HetMOO"),
        ("G3", "Het-RZDT2", "FixedRep3-S-HetMOO"),
        ("G3", "HD-Sparse-20", "NoRep-NoOCBA-S-HetMOO"),
        ("G3", "HD-Sparse-20", "FixedRep3-S-HetMOO"),
        # Gate G4: Non-Gaussian tail calibration + spectral vs permuted adversarial control
        ("G4", "HD-Skewed-20", "S-HetMOO"),
        ("G4", "HD-Skewed-20", "GaussPlugin-S-HetMOO"),
        ("G4", "HD-Spectral-30", "S-HetMOO"),
        ("G4", "HD-Spectral-30", "BoxSkeleton-S-HetMOO"),
        ("G4", "HD-Spectral-30-Permuted", "S-HetMOO"),
        ("G4", "HD-Spectral-30-Permuted", "BoxSkeleton-S-HetMOO"),
    ]

    jobs = [(g, p, m, s) for (g, p, m) in gate_specs for s in SEEDS]
    print(f"[Gates G1-G4] Launching {len(jobs)} runs ({len(gate_specs)} specs x {len(SEEDS)} seeds, N={BUDGET})...")
    t0 = time.perf_counter()

    # Use 6 workers to avoid over-subscribing PyTorch BLAS threads during BoTorch jobs
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    max_workers = min(os.cpu_count() or 4, 6)
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        records = list(pool.map(_evaluate_run, jobs))

    elapsed = time.perf_counter() - t0
    print(f"[Gates G1-G4] Finished all {len(records)} runs in {elapsed:.1f}s.\n")

    with open(RESULTS_DIR / "gates_g1_g4_runs.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)

    # Summarize table
    summary_rows: List[Dict[str, Any]] = []
    for g, p, m in gate_specs:
        sub = [r for r in records if r["gate"] == g and r["problem"] == p and r["method"] == m]
        hv_m, hv_s = _mean_std([r["hv_ratio"] for r in sub])
        igd_m, igd_s = _mean_std([r["igd_feas"] for r in sub])
        cvr_m, cvr_s = _mean_std([r["cvr"] for r in sub])
        vrmse_m, vrmse_s = _mean_std([r["logvar3_rmse"] for r in sub])
        dms_m, _ = _mean_std([r["avg_decision_ms"] for r in sub])
        w_m, _ = _mean_std([r["wall_time_sec"] for r in sub])
        q_m, _ = _mean_std([r["extra"].get("calibrated_q", np.nan) for r in sub])
        rho_m, _ = _mean_std([r["extra"].get("rho3", np.nan) for r in sub])
        row = {
            "gate": g,
            "problem": p,
            "method": m,
            "hv_ratio_mean": round(hv_m, 4),
            "hv_ratio_std": round(hv_s, 4),
            "igd_feas_mean": round(igd_m, 4) if np.isfinite(igd_m) else None,
            "cvr_mean": round(cvr_m, 4),
            "logvar3_rmse_mean": round(vrmse_m, 4) if np.isfinite(vrmse_m) else None,
            "avg_decision_ms": round(dms_m, 1),
            "wall_sec": round(w_m, 2),
            "cal_q": round(q_m, 3) if np.isfinite(q_m) else None,
            "rho3": round(rho_m, 3) if np.isfinite(rho_m) else None,
        }
        summary_rows.append(row)
        print(
            f"[{g}] {p:23s} | {m:22s} | HV%={hv_m:.4f}±{hv_s:.4f} | IGD={row['igd_feas_mean']} "
            f"| CVR={cvr_m:.3f} | logVarRMSE={row['logvar3_rmse_mean']} | dec={dms_m:.1f}ms | wall={w_m:.1f}s"
        )

    with open(RESULTS_DIR / "gates_g1_g4_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)

    # Evaluate automated Go/No-Go Pass/Fail verdicts
    def lookup(g: str, p: str, m: str) -> Dict[str, Any]:
        return next(r for r in summary_rows if r["gate"] == g and r["problem"] == p and r["method"] == m)

    g1_het = lookup("G1", "HD-Sparse-20", "S-HetMOO")
    g1_r1 = lookup("G1", "HD-Sparse-20", "R1-ZeroRep-S-HetMOO")
    g1_null_s = lookup("G1", "Homo-Null-20", "S-HetMOO")
    g1_null_p = lookup("G1", "Homo-Null-20", "Pooled-S-MOO")
    g1_rmse_drop = 1.0 - g1_het["logvar3_rmse_mean"] / max(g1_r1["logvar3_rmse_mean"], 1e-9)
    g1_null_deg = (g1_null_p["hv_ratio_mean"] - g1_null_s["hv_ratio_mean"]) / max(g1_null_p["hv_ratio_mean"], 1e-9)
    g1_pass = (g1_rmse_drop >= 0.40) and (g1_null_deg <= 0.02)

    g2_s = lookup("G2", "HD-Sparse-50", "S-HetMOO")
    g2_bt = lookup("G2", "HD-Sparse-50", "BoTorch-qLogNEHVI")
    g2_tan = lookup("G2", "HD-Sparse-50", "Tan-GPR-KG-Fixed")
    g2_pass = (
        (g2_s["hv_ratio_mean"] > g2_bt["hv_ratio_mean"] + 0.05)
        and (g2_s["hv_ratio_mean"] > g2_tan["hv_ratio_mean"] + 0.05)
        and (g2_s["avg_decision_ms"] < 500.0)
    )

    g3_rz2_s = lookup("G3", "Het-RZDT2", "S-HetMOO")
    g3_rz2_no = lookup("G3", "Het-RZDT2", "NoRep-NoOCBA-S-HetMOO")
    g3_rz2_fix = lookup("G3", "Het-RZDT2", "FixedRep3-S-HetMOO")
    g3_hd_no = lookup("G3", "HD-Sparse-20", "NoRep-NoOCBA-S-HetMOO")
    g3_hd_fix = lookup("G3", "HD-Sparse-20", "FixedRep3-S-HetMOO")
    g3_pass = (
        (g3_rz2_s["cvr_mean"] <= g3_rz2_no["cvr_mean"] + 0.01)
        and (g1_het["hv_ratio_mean"] >= g3_hd_fix["hv_ratio_mean"] - 0.01)
    )

    g4_sk_s = lookup("G4", "HD-Skewed-20", "S-HetMOO")
    g4_sk_g = lookup("G4", "HD-Skewed-20", "GaussPlugin-S-HetMOO")
    g4_sp_s = lookup("G4", "HD-Spectral-30", "S-HetMOO")
    g4_sp_b = lookup("G4", "HD-Spectral-30", "BoxSkeleton-S-HetMOO")
    g4_pm_s = lookup("G4", "HD-Spectral-30-Permuted", "S-HetMOO")
    g4_pm_b = lookup("G4", "HD-Spectral-30-Permuted", "BoxSkeleton-S-HetMOO")
    g4_cvr_drop = 1.0 - g4_sk_s["cvr_mean"] / max(g4_sk_g["cvr_mean"], 1e-9) if g4_sk_g["cvr_mean"] > 0 else 0.0

    md = [
        "# Phase 2 Causal Go/No-Go Gate Report (G1–G4, N=500, 5 Seeds)",
        "",
        f"- **Total runtime**: {elapsed:.1f}s across {len(records)} runs.",
        f"- **Gate G1 (Pure-Error Micro-Rep vs r=1 + Null Protection)**: {'PASS' if g1_pass else 'NEEDS TUNING'} "
        f"(logVar3 RMSE drop = **{100*g1_rmse_drop:.1f}%**, Homo-Null HV diff = **{100*g1_null_deg:+.2f}%**)",
        f"- **Gate G2 (d=50 Compression + TR vs Real BoTorch qLogNEHVI & Tan-GPR-KG)**: {'PASS' if g2_pass else 'NEEDS TUNING'} "
        f"(HV%: S-HetMOO **{g2_s['hv_ratio_mean']:.4f}** vs BoTorch **{g2_bt['hv_ratio_mean']:.4f}** vs Tan **{g2_tan['hv_ratio_mean']:.4f}**, dec = **{g2_s['avg_decision_ms']:.1f}ms**)",
        f"- **Gate G3 (Explore-Replicate + Finalist OCBA vs Fixed-3 / No-Rep)**: {'PASS' if g3_pass else 'NEEDS TUNING'} "
        f"(RZDT2 CVR: {g3_rz2_s['cvr_mean']:.3f} vs NoOCBA {g3_rz2_no['cvr_mean']:.3f}; HD-20 HV%: {g1_het['hv_ratio_mean']:.4f} vs Fix3 {g3_hd_fix['hv_ratio_mean']:.4f})",
        f"- **Gate G4 (Non-Gaussian Tail Calibration + Spectral vs Permuted Control)**: "
        f"Skewed CVR: **{g4_sk_s['cvr_mean']:.3f}** vs GaussPlugin **{g4_sk_g['cvr_mean']:.3f}** (drop={100*g4_cvr_drop:.1f}%, cal_q={g4_sk_s['cal_q']}); "
        f"Spectral-30 HV%: DCT **{g4_sp_s['hv_ratio_mean']:.4f}** vs Box **{g4_sp_b['hv_ratio_mean']:.4f}**; "
        f"Permuted HV%: DCT **{g4_pm_s['hv_ratio_mean']:.4f}** vs Box **{g4_pm_b['hv_ratio_mean']:.4f}**",
        "",
        "## Full Gate Metrics Table",
        "",
        "| Gate | Benchmark | Method | Feasible HV% | Feasible IGD | CVR | logVar3 RMSE | Dec (ms) | Wall (s) | cal_q | rho3 |",
        "| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in summary_rows:
        md.append(
            f"| {r['gate']} | {r['problem']} | {r['method']} | {r['hv_ratio_mean']:.4f} ± {r['hv_ratio_std']:.4f} "
            f"| {r['igd_feas_mean']} | {r['cvr_mean']:.3f} | {r['logvar3_rmse_mean']} "
            f"| {r['avg_decision_ms']:.1f} | {r['wall_sec']:.1f} | {r['cal_q']} | {r['rho3']} |"
        )
    (RESULTS_DIR / "gates_g1_g4_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nSaved full gate report to: {RESULTS_DIR / 'gates_g1_g4_report.md'}")


if __name__ == "__main__":
    main()
