"""Unified Experiment Runner & Ultra-High-Parallel Shard Worker for SHetKG (`s_hetmoo_v2`).

Supports:
  - Full SHetKG + 5 clean single-flag component ablations:
      SHetKG, SHetKG-Unrep, SHetKG-Gauss, SHetKG-Hom, SHetKG-NoBasis, SHetKG-FixedStage
    plus optional beta-sensitivity variants (SHetKG-Beta15, SHetKG-Beta30).
  - All 5 untouched faithful published external comparators from `baselines/sota_baselines.py`:
      BoTorch-qLogNEHVI, SAASBO-cMOO, MORBO-c, hetGP-cParEGO, SK-MOO-MOCBA.
  - All 10 synthetic benchmarks + both 24D operational simulators (ED-Staff-24, Microgrid-BESS-24)
    with strict paired CRN OOS evaluation and zero-leakage iterative trajectory checkpoints.
  - Exact single-thread BLAS/PyTorch isolation per worker and atomic per-item checkpointing.
"""

from __future__ import annotations

import os

# Enforce single-thread BLAS BEFORE numpy/scipy/torch load to maximize HPC throughput!
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

import argparse
import json
import multiprocessing as mp
import socket
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from baselines.sota_baselines import (
    BoTorchQLogNEHVIBaseline,
    HetGPCParEGOBaseline,
    MORBOcBaseline,
    MethodRunResult,
    SAASBOCMOOBaseline,
    SKMOOMOCBABaseline,
)
from benchmarks.synthetic_suite import HetDiscreteMOOProblem, build_synthetic_suite
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
from phase0_tan_errata.problems import compute_gd, compute_hv_2d, compute_igd, pareto_nondominated_mask
from s_hetmoo_v2.optimizer_v2 import SHetKGConfig, SHetKGOptimizer


SHETKG_VARIANTS: Dict[str, Dict[str, Any]] = {
    "SHetKG": {},
    "SHetKG-Unrep": {"allow_replication": False},
    "SHetKG-Gauss": {"use_sectp": False},
    "SHetKG-Hom": {"use_heteroscedastic": False},
    "SHetKG-NoBasis": {"allow_spectral_basis": False},
    "SHetKG-FixedStage": {"fixed_stage_mode": True},
    "SHetKG-Beta15": {"beta_risk": 0.15},
    "SHetKG-Beta20": {"beta_risk": 0.20},
    "SHetKG-Beta30": {"beta_risk": 0.30},
}


def _build_problem(prob_name: str) -> HetDiscreteMOOProblem:
    if prob_name == "ED-Staff-24":
        return EDStaffing24Problem(tau_p90_wait_hr=0.75, alpha=0.05)
    if prob_name == "Microgrid-BESS-24":
        return MicrogridBESS24Problem(tau_feeder_mw=3.65, alpha=0.05)
    return build_synthetic_suite()[prob_name]


def run_single_experiment(
    prob_name: str,
    budget: int,
    method: str,
    seed: int,
    n_oos: int = 1000,
    record_trace: bool = False,
) -> Dict[str, Any]:
    """Execute one completely isolated (problem, budget, method, seed) run with exact OOS evaluation."""
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"
    try:
        import torch
        torch.set_num_threads(1)
    except Exception:
        pass

    prob = _build_problem(prob_name)
    is_ops = prob_name in ("ED-Staff-24", "Microgrid-BESS-24")

    shetkg_res = None
    if method in SHETKG_VARIANTS:
        overrides = dict(SHETKG_VARIANTS[method])
        if budget >= 800:
            ckpts = (100, 150, 200, 250, 300, 400, 500, 600, 700)
        else:
            ckpts = tuple(sorted({int(round(budget * f)) for f in (0.25, 0.40, 0.55, 0.70, 0.85)}))
        cfg = SHetKGConfig(
            total_budget=int(budget),
            record_trace=bool(record_trace),
            trace_checkpoints=ckpts if record_trace else None,
            **overrides,
        )
        shetkg_res = SHetKGOptimizer(prob, cfg, method_name=method).run(seed=int(seed))
        res = MethodRunResult(
            method_name=method,
            problem_name=prob.name,
            seed=int(seed),
            total_budget=int(budget),
            total_evals=shetkg_res.total_evals,
            wall_time_sec=shetkg_res.wall_time_sec,
            avg_decision_ms=shetkg_res.avg_decision_ms,
            recommended_x=shetkg_res.recommended_x,
            n_unique_designs=shetkg_res.n_unique_designs,
            extra={
                "n_init": shetkg_res.n_init_evals,
                "n_seq_explore": shetkg_res.n_seq_explore,
                "n_seq_rep": shetkg_res.n_seq_replicate,
                "basis": shetkg_res.selected_basis,
                "basis_delta_ev": round(float(shetkg_res.basis_delta_ev), 3),
                "mu_delta0": round(float(shetkg_res.tail_model.mu_delta0), 4),
                "sectp_omega0": round(float(shetkg_res.sectp_omega0), 4),
                "sectp_tau_delta": round(float(shetkg_res.sectp_tau_delta), 4),
                "n_var3_terms": int(shetkg_res.n_var3_terms),
                "c_kappa3": round(float(shetkg_res.models[2].c_kappa), 3),
            },
            log_var3_pred_fn=lambda X_q, m=shetkg_res.models[2], p=prob: m.predict_log_var(p.normalize(X_q))[0],
        )
    elif method == "BoTorch-qLogNEHVI":
        res = BoTorchQLogNEHVIBaseline(prob, total_budget=int(budget)).run(int(seed))
    elif method == "SAASBO-cMOO":
        res = SAASBOCMOOBaseline(prob, total_budget=int(budget)).run(int(seed))
    elif method == "MORBO-c":
        res = MORBOcBaseline(prob, total_budget=int(budget)).run(int(seed))
    elif method == "hetGP-cParEGO":
        res = HetGPCParEGOBaseline(prob, total_budget=int(budget)).run(int(seed))
    elif method == "SK-MOO-MOCBA":
        res = SKMOOMOCBABaseline(prob, total_budget=int(budget)).run(int(seed))
    else:
        raise ValueError(f"Unknown method: {method}")

    rec_x = np.unique(res.recommended_x, axis=0)

    if is_ops:
        oos_seed = (880000 if prob_name == "ED-Staff-24" else 920000) + int(seed)
        oos_t0 = time.perf_counter()
        f12_oos, viol_oos, q95_oos = prob.evaluate_oos(rec_x, n_oos=int(n_oos), seed=oos_seed)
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
        trace_out: List[Dict[str, Any]] = []
        if shetkg_res is not None and shetkg_res.trace:
            for snap in shetkg_res.trace:
                rx_s = np.unique(snap["recommended_x"], axis=0)
                f12_s, viol_s, _ = prob.evaluate_oos(rx_s, n_oos=int(n_oos), seed=oos_seed)
                fs_s = viol_s <= prob.alpha + 1e-9
                hv_s = (
                    compute_hv_2d(f12_s[fs_s][pareto_nondominated_mask(f12_s[fs_s])], prob.hv_ref)
                    if np.any(fs_s)
                    else 0.0
                )
                trace_out.append(
                    {
                        "evals": int(snap["evals"]),
                        "n_unique": int(snap["n_unique"]),
                        "n_seq_rep": int(snap["n_seq_rep"]),
                        "n_rec": int(len(rx_s)),
                        "n_feas_strict": int(np.sum(fs_s)),
                        "oos_hv_strict": round(float(hv_s), 6),
                        "oos_cvr_strict": round(float(1.0 - np.mean(fs_s)), 6),
                        "oos_mean_viol": round(float(np.mean(viol_s)), 6),
                    }
                )
        extra = dict(res.extra)
        if trace_out:
            extra["trace"] = trace_out

        return {
            "problem": prob_name,
            "budget": int(budget),
            "method": method,
            "seed": int(seed),
            "n_oos": int(n_oos),
            "total_evals": int(res.total_evals),
            "oos_evals": int(n_oos * len(rec_x)),
            "total_physical_evals": int(res.total_evals + n_oos * len(rec_x)),
            "n_unique_designs": int(res.n_unique_designs),
            "n_rec": int(len(rec_x)),
            "n_feas_strict": int(np.sum(feas_strict)),
            "n_feas_tol": int(np.sum(feas_tol)),
            "all_rec_feasible_strict": bool(np.all(feas_strict)),
            "oos_hv_strict": round(float(hv_strict), 6),
            "oos_hv_tol": round(float(hv_tol), 6),
            "oos_cvr_strict": round(float(1.0 - np.mean(feas_strict)), 6),
            "oos_cvr_tol": round(float(1.0 - np.mean(feas_tol)), 6),
            "oos_mean_viol": round(float(np.mean(viol_oos)), 6),
            "oos_max_viol": round(float(np.max(viol_oos)), 6),
            "oos_wall_sec": round(time.perf_counter() - oos_t0, 3),
            "avg_decision_ms": round(float(res.avg_decision_ms), 2),
            "wall_time_sec": round(float(res.wall_time_sec), 2),
            "recommended_x": rec_x.tolist(),
            "oos_f12": np.round(f12_oos, 6).tolist(),
            "oos_viol_probs": np.round(viol_oos, 6).tolist(),
            "extra": extra,
        }

    # Synthetic benchmark with exact analytical ground truth
    _, F_pf, true_hv = prob.reference_front()
    probe_rng = np.random.default_rng(999999)
    X_probe = np.column_stack(
        [probe_rng.integers(prob.x_lower[j], prob.x_upper[j] + 1, size=1000) for j in range(prob.dim)]
    )
    true_eta3 = 2.0 * np.log(np.maximum(prob.true_stds(X_probe)[:, 2], 1e-8))
    logvar3_rmse = None
    if res.log_var3_pred_fn is not None:
        pred_eta3 = np.asarray(res.log_var3_pred_fn(X_probe), dtype=float)
        logvar3_rmse = round(float(np.sqrt(np.mean((pred_eta3 - true_eta3) ** 2))), 6)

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

    trace_out = []
    if shetkg_res is not None and shetkg_res.trace:
        for snap in shetkg_res.trace:
            rx_s = np.unique(snap["recommended_x"], axis=0)
            fs_s = prob.is_truly_feasible(rx_s)
            nf_s = int(np.sum(fs_s))
            cvr_s = float(1.0 - nf_s / len(rx_s)) if len(rx_s) > 0 else 1.0
            if nf_s > 0:
                ff_s = prob.true_means(rx_s[fs_s])[:, :2]
                fnd_s = ff_s[pareto_nondominated_mask(ff_s)]
                hvr_s = compute_hv_2d(fnd_s, prob.hv_ref) / true_hv if true_hv > 0 else 0.0
                gd_s = round(compute_gd(fnd_s, F_pf), 6)
                igd_s = round(compute_igd(fnd_s, F_pf), 6)
            else:
                hvr_s, gd_s, igd_s = 0.0, None, None
            trace_out.append(
                {
                    "evals": int(snap["evals"]),
                    "n_unique": int(snap["n_unique"]),
                    "n_seq_rep": int(snap["n_seq_rep"]),
                    "n_rec": int(len(rx_s)),
                    "n_feas": nf_s,
                    "hv_ratio": round(float(hvr_s), 6),
                    "gd_feas": gd_s,
                    "igd_feas": igd_s,
                    "cvr": round(cvr_s, 6),
                }
            )
    extra = dict(res.extra)
    if trace_out:
        extra["trace"] = trace_out

    return {
        "problem": prob_name,
        "budget": int(budget),
        "method": method,
        "seed": int(seed),
        "total_evals": int(res.total_evals),
        "n_unique_designs": int(res.n_unique_designs),
        "true_hv": round(float(true_hv), 6),
        "hv_feas": round(float(hv_feas), 6),
        "hv_ratio": round(float(hv_ratio), 6),
        "gd_feas": gd_feas,
        "igd_feas": igd_feas,
        "n_rec": int(n_rec),
        "n_feas": int(n_feas),
        "cvr": round(cvr, 6),
        "max_viol": round(max_viol, 6) if np.isfinite(max_viol) else None,
        "logvar3_rmse": logvar3_rmse,
        "avg_decision_ms": round(float(res.avg_decision_ms), 2),
        "wall_time_sec": round(float(res.wall_time_sec), 2),
        "extra": extra,
    }


def _exec_item(item: Dict[str, Any]) -> Dict[str, Any]:
    rec = run_single_experiment(
        prob_name=item["problem"],
        budget=int(item["budget"]),
        method=item["method"],
        seed=int(item["seed"]),
        n_oos=int(item.get("n_oos", 1000)),
        record_trace=bool(item.get("record_trace", False)),
    )
    rec["_item_key"] = item["item_key"]
    rec["_manifest_idx"] = int(item["idx"])
    rec["_host"] = socket.gethostname()
    return rec


def main() -> None:
    parser = argparse.ArgumentParser(description="SHetKG Ultra-Parallel Shard Worker")
    parser.add_argument("--manifest", required=True, type=str)
    parser.add_argument("--start", required=True, type=int)
    parser.add_argument("--end", required=True, type=int)
    parser.add_argument("--workers", required=True, type=int)
    parser.add_argument("--out-dir", required=True, type=str)
    parser.add_argument("--shard-tag", default="", type=str)
    args = parser.parse_args()

    m_data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    all_items: List[Dict[str, Any]] = m_data["items"]
    s_idx, e_idx = int(args.start), int(args.end)
    slice_items = all_items[s_idx:e_idx]

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = args.shard_tag or f"shard_{s_idx:05d}_{e_idx:05d}"
    jsonl_path = out_dir / f"{tag}.jsonl"
    done_path = out_dir / f"{tag}.done.json"

    # Resume safely from already completed keys in this shard
    done_keys = set()
    if jsonl_path.exists():
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                obj = json.loads(line)
                done_keys.add(obj["_item_key"])

    pending = [it for it in slice_items if it["item_key"] not in done_keys]
    # LPT ordering inside shard
    pending.sort(key=lambda it: -float(it.get("weight", 1.0)))

    t0 = time.monotonic()
    completed = len(done_keys)
    total = len(slice_items)
    failures: List[Dict[str, Any]] = []

    if pending:
        # Use spawn context on Linux/Windows to eliminate OpenBLAS/PyTorch fork deadlocks on HPC!
        mp_ctx = mp.get_context("spawn")
        with ProcessPoolExecutor(max_workers=max(1, int(args.workers)), mp_context=mp_ctx) as ex:
            fut_map = {ex.submit(_exec_item, it): it for it in pending}
            for fut in as_completed(fut_map):
                it = fut_map[fut]
                try:
                    rec = fut.result()
                    with jsonl_path.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                        f.flush()
                        os.fsync(f.fileno())
                    completed += 1
                    print(
                        "SCHEDULEURM_PROGRESS "
                        + json.dumps(
                            {
                                "current": completed,
                                "total": total,
                                "unit": "run",
                                "elapsed_seconds": round(time.monotonic() - t0, 2),
                                "shard": tag,
                            }
                        ),
                        flush=True,
                    )
                except Exception as exc:
                    failures.append(
                        {
                            "item_key": it["item_key"],
                            "error": str(exc),
                            "traceback": traceback.format_exc(),
                        }
                    )

    if failures:
        fail_path = out_dir / f"{tag}.failures.json"
        fail_path.write_text(json.dumps(failures, indent=2), encoding="utf-8")
        raise RuntimeError(f"Shard {tag} had {len(failures)} failures: {failures[0]['error']}")

    done_path.write_text(
        json.dumps(
            {
                "shard": tag,
                "start": s_idx,
                "end": e_idx,
                "completed": completed,
                "total": total,
                "host": socket.gethostname(),
                "elapsed_sec": round(time.monotonic() - t0, 2),
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
