"""Single-threaded experiment workers and paired post-run evaluation for FH-HetKG."""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import socket
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from importlib.util import find_spec
from pathlib import Path

for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"

# The frozen problem and comparator modules use top-level sibling imports.
project = str(Path(__file__).resolve().parents[1])
if project not in sys.path:
    sys.path.insert(0, project)

import numpy as np

from baselines import sota_baselines as baselines
from phase0_tan_errata.problems import compute_gd, compute_hv_2d, compute_igd, pareto_nondominated_mask
from s_hetmoo_v2 import SHetKGConfig, SHetKGOptimizer
from s_hetmoo_v2.runner_v2 import SHETKG_VARIANTS, _build_problem
from s_hetmoo_v3.fh_chv_kg import realized_utility


FH_HETKG_VARIANTS = {
    "FH-HetKG": {},
    "FH-HetKG-Hom": {"use_heteroscedastic": False},
    "FH-HetKG-Gauss": {"use_tail_gp": False},
    "FH-HetKG-Unrep": {"allow_replication": False},
    "FH-HetKG-NoBasis": {"allow_spectral_basis": False},
    "FH-HetKG-Myopic": {"horizon_mode": "myopic"},
    "FH-HetKG-FixedStage": {"horizon_mode": "fixed_stage"},
    "FH-HetKG-PureBinTail": {"tail_mode": "pure_binomial"},
    "FH-HetKG-ScoreTail": {"tail_mode": "residual_score"},
}
COMPARATORS = {
    "BoTorch-qLogNEHVI": baselines.BoTorchQLogNEHVIBaseline,
    "SAASBO-cMOO": baselines.SAASBOCMOOBaseline,
    "MORBO-c": baselines.MORBOcBaseline,
    "hetGP-cParEGO": baselines.HetGPCParEGOBaseline,
    "SK-MOO-MOCBA": baselines.SKMOOMOCBABaseline,
}
OOS_OFFSETS = {"ED-Staff-24": 880000, "Microgrid-BESS-24": 920000}


def _solve(prob, budget, method, seed, record_trace):
    if method in COMPARATORS:
        run = COMPARATORS[method](prob, total_budget=budget).run(seed)
        return run, dict(run.extra), run.log_var3_pred_fn, []

    checkpoints = None
    if record_trace:
        checkpoints = ((100, 150, 200, 250, 300, 400, 500, 600, 700) if budget >= 800
                       else tuple(sorted({round(budget * f) for f in (0.25, 0.40, 0.55, 0.70, 0.85)})))
    kwargs = dict(total_budget=budget, record_trace=record_trace, trace_checkpoints=checkpoints)
    if method in FH_HETKG_VARIANTS:
        from s_hetmoo_v3.optimizer_v3 import FHHetKGConfig, FHHetKGOptimizer

        cfg = FHHetKGConfig(**kwargs, **FH_HETKG_VARIANTS[method])
        run = FHHetKGOptimizer(prob, cfg).run(seed=seed)
        extra = dict(basis_rate=float(run.basis_rate), tau_eta3=float(run.models[2].tau_eta),
                     tail_mode=cfg.tail_mode, horizon_mode=cfg.horizon_mode,
                     n_admitted=run.n_admitted,
                     recommended_p_feas=run.recommended_p_feas[
                         np.unique(run.recommended_x, axis=0, return_index=True)[1]].tolist())
        if run.tail_model is not None:
            extra.update(mu_delta0=float(run.tail_model.mu_delta0), tau_delta=float(run.tail_model.tau_delta))
    elif method in SHETKG_VARIANTS:
        cfg = SHetKGConfig(**kwargs, **SHETKG_VARIANTS[method])
        run = SHetKGOptimizer(prob, cfg, method_name=method).run(seed=seed)
        extra = dict(mu_delta0=float(run.tail_model.mu_delta0), sectp_omega0=float(run.sectp_omega0),
                     sectp_tau_delta=float(run.sectp_tau_delta), n_var3_terms=int(run.n_var3_terms),
                     c_kappa3=float(run.models[2].c_kappa))
    else:
        raise ValueError(f"Unknown method: {method}")

    extra.update(n_init=int(run.n_init_evals), n_seq_explore=int(run.n_seq_explore),
                 n_seq_rep=int(run.n_seq_replicate), basis=run.selected_basis,
                 basis_delta_ev=float(run.basis_delta_ev))

    def predict_logvar3(x):
        return run.models[2].predict_log_var(prob.normalize(x))[0]

    return run, extra, predict_logvar3, run.trace


def _utility(prob, f, feasible):
    """Use the same dimensionless reference rectangle and beta for every method."""
    return float(realized_utility(f / np.asarray(prob.hv_ref), feasible, beta_risk=0.25))


def _synthetic_metrics(prob, sets, predict_logvar3):
    _, reference, hv_ref = prob.reference_front()
    rows = []
    for x in sets:
        feasible = prob.is_truly_feasible(x)
        f = prob.true_means(x)[:, :2]
        front = f[feasible]
        front = front[pareto_nondominated_mask(front)]
        hv = compute_hv_2d(front, prob.hv_ref)
        rows.append(dict(
            n_rec=len(x), n_feas=int(feasible.sum()), hv_feas=hv,
            hv_ratio=hv / hv_ref if hv_ref else 0.0, cvr=1.0 - float(feasible.mean()) if len(x) else 1.0,
            gd_feas=compute_gd(front, reference) if len(front) else None,
            igd_feas=compute_igd(front, reference) if len(front) else None,
            u_beta=_utility(prob, f, feasible),
        ))
    logvar3_rmse = None
    if predict_logvar3 is not None:
        rng = np.random.default_rng(999999)
        probe = np.column_stack([rng.integers(lo, hi + 1, size=1000)
                                 for lo, hi in zip(prob.x_lower, prob.x_upper)])
        true_eta = 2 * np.log(prob.true_stds(probe)[:, 2])
        pred_eta = np.asarray(predict_logvar3(probe)).reshape(len(probe))
        logvar3_rmse = float(np.sqrt(np.mean((pred_eta - true_eta) ** 2)))
    margins = prob.true_chance_margin(sets[0])
    rows[0].update(true_hv=hv_ref, logvar3_rmse=logvar3_rmse,
                   max_viol=max(0.0, float(margins.max())) if len(margins) else None)
    return rows


def _oos_metrics(prob, sets, n_oos, seed):
    """Each design uses the same independent scenario stream across methods and snapshots."""
    started = time.perf_counter()
    x, index = np.unique(np.vstack(sets), axis=0, return_inverse=True)
    f_all, violations, q95 = prob.evaluate_oos(x, n_oos=n_oos, seed=seed)
    groups = np.split(index.ravel(), np.cumsum([len(s) for s in sets[:-1]], dtype=int))
    rows = []
    for idx in groups:
        f, v = f_all[idx], violations[idx]
        strict = v <= prob.alpha
        tol = v <= prob.alpha + 0.015
        rows.append(dict(
            n_rec=len(idx), n_feas_strict=int(strict.sum()), n_feas_tol=int(tol.sum()),
            all_rec_feasible_strict=bool(len(idx) and strict.all()),
            oos_hv_strict=compute_hv_2d(f[strict], prob.hv_ref),
            oos_hv_tol=compute_hv_2d(f[tol], prob.hv_ref),
            oos_cvr_strict=1.0 - float(strict.mean()) if len(idx) else 1.0,
            oos_cvr_tol=1.0 - float(tol.mean()) if len(idx) else 1.0,
            oos_mean_viol=float(v.mean()) if len(idx) else None,
            oos_max_viol=float(v.max()) if len(idx) else None,
            u_beta=_utility(prob, f, strict),
        ))
    # The two operational simulators supply neither a reference front nor analytic variances.
    final = groups[0]
    rows[0].update(n_oos=n_oos, oos_evals=n_oos * len(x), oos_final_evals=n_oos * len(final),
                   oos_f12=f_all[final].tolist(), oos_viol_probs=violations[final].tolist(),
                   oos_q95=q95[final].tolist(), oos_wall_sec=time.perf_counter() - started,
                   gd_feas=None, igd_feas=None, logvar3_rmse=None)
    return rows


def run_single_experiment(prob_name: str, budget: int, method: str, seed: int,
                          n_oos: int = 1000, record_trace: bool = False) -> dict:
    """Finish the entire search before accessing analytic responses or held-out scenarios."""
    if find_spec("torch") is not None:
        import torch

        torch.set_num_threads(1)
    prob = _build_problem(prob_name)
    run, extra, predict, trace = _solve(prob, budget, method, seed, record_trace)
    if run.total_evals != budget:
        raise ValueError(f"{method} spent {run.total_evals} evaluations, expected {budget}")
    sets = [np.unique(x, axis=0) for x in [run.recommended_x, *(s["recommended_x"] for s in trace)]]
    if prob_name in OOS_OFFSETS:
        metrics = _oos_metrics(prob, sets, n_oos, OOS_OFFSETS[prob_name] + seed)
    else:
        metrics = _synthetic_metrics(prob, sets, predict)
    if method in FH_HETKG_VARIANTS:
        # A safest-design fallback has operational utility but no certified area.
        for row, snapshot in zip(metrics, [extra, *trace]):
            row["u_beta_certified"] = row["u_beta"] if snapshot["n_admitted"] else 0.0
    if trace:
        extra["trace"] = [dict(row, evals=int(s["evals"]), n_unique=int(s["n_unique"]),
                               n_seq_rep=int(s["n_seq_rep"])) for s, row in zip(trace, metrics[1:])]
        for row, snap in zip(extra["trace"], trace):
            if "n_admitted" in snap:
                row["n_admitted"] = snap["n_admitted"]
    return dict(
        problem=prob_name, budget=budget, method=method, seed=seed,
        total_evals=int(run.total_evals), n_unique_designs=int(run.n_unique_designs),
        total_physical_evals=budget + metrics[0].get("oos_evals", 0),
        n_replications=int(run.total_evals - run.n_unique_designs),
        avg_decision_ms=float(run.avg_decision_ms), wall_time_sec=float(run.wall_time_sec),
        basis_rate=extra.get("basis_rate"), tau_eta3=extra.get("tau_eta3"),
        recommended_x=sets[0].tolist(), extra=extra, **metrics[0],
    )


def _exec_item(item):
    record = run_single_experiment(item["problem"], int(item["budget"]), item["method"],
                                   int(item["seed"]), int(item.get("n_oos", 1000)),
                                   bool(item.get("record_trace", False)))
    record.update(_item_key=item["item_key"], _manifest_idx=int(item["idx"]), _host=socket.gethostname())
    return record


def _atomic_write(path: Path, content: str):
    """Publish a complete shard checkpoint in one same-directory rename."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


def main():
    parser = argparse.ArgumentParser(description="FH-HetKG manifest shard worker")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--workers", type=int, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--shard-tag", default="")
    args = parser.parse_args()
    items = json.loads(args.manifest.read_text(encoding="utf-8"))["items"][args.start:args.end]
    tag = args.shard_tag or f"shard_{args.start:05d}_{args.end:05d}"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    path = args.out_dir / f"{tag}.jsonl"
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    done = {json.loads(line)["_item_key"] for line in content.splitlines() if line.strip()}
    # A comparator can fail after consuming observations. Preserve its evidence on resume.
    failure_path = args.out_dir / f"{tag}.failures.json"
    failures = json.loads(failure_path.read_text(encoding="utf-8")) if failure_path.exists() else []
    recorded = done | {failure["item_key"] for failure in failures}
    expected = {item["item_key"] for item in items}
    if len(expected) != len(items) or not recorded <= expected:
        raise ValueError(f"Manifest and checkpoint keys disagree for {tag}")
    pending = [item for item in items if item["item_key"] not in recorded]
    pending.sort(key=lambda item: -float(item.get("weight", 1.0)))
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=mp.get_context("spawn")) as pool:
        futures = {pool.submit(_exec_item, item): item["item_key"] for item in pending}
        for future in as_completed(futures):
            key = futures[future]
            try:
                line = json.dumps(future.result(), allow_nan=False)
            except Exception as exc:
                failure = dict(item_key=key, error=str(exc), traceback=traceback.format_exc())
                if isinstance(exc, baselines.BaselineFitError):
                    failure.update(observed_x=exc.observed_x.tolist(), observed_y=exc.observed_y.tolist())
                failures.append(failure)
                _atomic_write(failure_path, json.dumps(failures, indent=2))
                continue
            content += line + "\n"
            _atomic_write(path, content)
            done.add(key)
            print("SCHEDULEURM_PROGRESS " + json.dumps(dict(
                current=len(done), total=len(items), unit="run", shard=tag,
                elapsed_seconds=round(time.monotonic() - start, 2))), flush=True)
    if failures:
        raise RuntimeError(f"Shard {tag} had {len(failures)} failures: {failures[0]['error']}")
    summary = dict(shard=tag, start=args.start, end=args.end, completed=len(done), total=len(items),
                   host=socket.gethostname(), elapsed_sec=round(time.monotonic() - start, 2))
    _atomic_write(args.out_dir / f"{tag}.done.json", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
