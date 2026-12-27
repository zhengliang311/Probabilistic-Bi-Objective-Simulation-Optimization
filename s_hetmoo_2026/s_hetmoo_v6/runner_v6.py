"""Single-threaded FH-HetKG workers with the frozen paired evaluation protocol."""

import argparse
import hashlib
import json
import math
import multiprocessing as mp
import os
import platform
import socket
import sys
import time
import traceback
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import scipy
from threadpoolctl import threadpool_info, threadpool_limits
from s_hetmoo_v3 import runner_v3 as frozen
from s_hetmoo_v3.runner_v3 import OOS_OFFSETS, _atomic_write, _build_problem
from s_hetmoo_v6.optimizer_v6 import FH_HETKG_V6_VARIANTS, FHHetKGConfig, FHHetKGOptimizer


DEV_SEEDS = range(100, 105)
RESPONSE_FIELDS = ("trend_ntrend", "trend_info_R_b", "link_sat_low_count",
                   "link_sat_high_count", "link_prox_count")
LOG_FIELDS = ("tau_eta3", "prequential_D_var3", "prequential_D_tail", "basis_locked",
              "basis_delta_pred", "basis_new_sites_count", "n_seq_rep", "n_eligible", "n_admitted",
              "no_eligible_in_box", "two_cover_gap", "two_cover_gap_frechet",
              "two_cover_gap_frechet_opt", "lp_dual_gap_mean", "fit_nonconverged_count",
              "first_eligible_step", "reserved_block_hist", "committed_block_hist",
              "delivered_block_hist", "released_capacity_total", "early_abandon_count",
              "recourse_resize_count", "omission_bound_mean", "branch_lp_gap_mean",
              "tail_switch_count", "active_tail_final", "inference_exception_count",
              "nonmonotone_rho_count", "entry_count", "exit_count",
              "wall_breakdown", "n_audits", "n_audit_repeats", *RESPONSE_FIELDS)
CONFIG_FIELDS = ("tail_mode", "alloc_mode", "anchor_mode", "use_heteroscedastic", "use_tail_gp",
                 "allow_replication", "allow_spectral_basis")


def environment():
    libs = [{k: lib[k] for k in ("internal_api", "version", "num_threads")}
            for lib in threadpool_info() if lib["user_api"] == "blas"]
    return dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                blas=libs)


def v6_source_sha256(hashes):
    """Bind both names and bytes of the v6 Python files in the source manifest."""
    files = {name: digest for name, digest in hashes.items()
             if name.startswith("s_hetmoo_v6/") and name.endswith(".py") and name.count("/") == 1}
    return hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


V6_SOURCE_SHA256 = v6_source_sha256({
    f"s_hetmoo_v6/{p.name}": hashlib.sha256(p.read_bytes()).hexdigest()
    for p in Path(__file__).resolve().parent.glob("*.py")})


def resolved_config(cfg):
    return {key: getattr(cfg, key) for key in CONFIG_FIELDS}


def shard_binding(items, source_sha256):
    if any(item["seed"] not in DEV_SEEDS for item in items):
        raise ValueError("Only development seeds 100 through 104 are allowed")
    methods = sorted({item["method"] for item in items})
    configs = {m: resolved_config(FHHetKGConfig(**FH_HETKG_V6_VARIANTS[m])) for m in methods}
    return dict(v6_source_sha256=source_sha256, variant_configs=configs)


def matches_fields(record, expected):
    # JSON comparison distinguishes a boolean config switch from the integer 0 or 1.
    return isinstance(record, dict) and all(
        k in record and json.dumps(record[k], sort_keys=True) == json.dumps(v, sort_keys=True)
        for k, v in expected.items())


def validate_binding(row, item, binding):
    if row.get("v6_source_sha256") != binding["v6_source_sha256"]:
        raise ValueError("v6 source mismatch")
    expected = binding["variant_configs"][item["method"]]
    if not matches_fields(row, {"config": expected}):
        raise ValueError("variant config mismatch")


def validate_accounting(row):
    """Match every delivery to its commitment and reconcile the paid audit calendar."""
    extra, budget = row["extra"], row["budget"]
    jobs, t0 = extra["per_decision"], extra["n_init"]
    audits = {t0 + k*k for k in range(5, math.isqrt(budget - t0) + 1)}
    lock = extra["basis_lock_step"]
    recourse = row["config"]["alloc_mode"] == "recourse"
    cursor = t0 + 1
    for job in jobs:
        if cursor in audits:
            cursor += 1
        h, b = job["reserved"], job["committed"]
        if (job["step"] != cursor or not 1 <= b <= h <= 8 or cursor + h > budget + 1
                or (lock is not None and cursor <= lock < cursor + h - 1)
                or not 1 <= job["static_block"] <= h or (not recourse and b != job["static_block"])
                or job["delivered"] != b or job["released"] != h - b
                or not audits.isdisjoint(range(cursor, cursor + h))):
            raise ValueError("invalid reservation, commitment, release or delivery")
        if recourse and h > 1:
            z = job["z_obs"]
            if (z is None or len(z) != 3 or not all(map(math.isfinite, z))
                    or not 0 <= job["branch_lp_gap"] < math.inf):
                raise ValueError("missing probe outcome or invalid branch certificate")
        cursor += b
    for name in ("reserved", "committed", "delivered"):
        key = name + "_block_hist"
        counts = dict(Counter(j[name] for j in jobs))
        if any(counts != {int(k): v for k, v in d[key].items()} for d in (row, extra)):
            raise ValueError(f"{name} histogram disagrees with decisions")
    if (row["committed_block_hist"] != row["delivered_block_hist"]
            or sum(j["released"] for j in jobs) != row["released_capacity_total"]
            or row["released_capacity_total"] != extra["released_capacity_total"]
            or len(audits) != row["n_audits"]
            or sum(j["delivered"] for j in jobs) + len(audits) != budget - t0):
        raise ValueError("block counts, releases or payments disagree")


def validate_v6_record(row, item, binding):
    if (item["seed"] not in DEV_SEEDS
            or any(row[k] != item[k] for k in ("problem", "budget", "method", "seed"))
            or row["_manifest_idx"] != item["idx"] or row["total_evals"] != item["budget"]):
        raise ValueError("run identity or budget mismatch")
    validate_binding(row, item, binding)
    if not matches_fields(row["extra"], row["config"]):
        raise ValueError("variant config mismatch")
    validate_accounting(row)
    if (not 0 <= row["two_cover_gap_frechet"] < math.inf
            or any(r["u_beta_certified"] != (r["u_beta"] if r["n_admitted"] else 0.)
                   for r in (row, *row["extra"].get("trace", ())))):
        raise ValueError("invalid returned-path gap or certified utility")


@threadpool_limits.wrap(limits=1, user_api="blas")
def run_single_experiment(prob_name: str, budget: int, method: str, seed: int,
                          n_oos: int = 1000, record_trace: bool = False) -> dict:
    """Access hidden truth and the paired held-out stream only after terminal selection."""
    if seed not in DEV_SEEDS:
        raise ValueError("Only development seeds 100 through 104 are allowed")
    prob = _build_problem(prob_name)
    if budget == 500:
        checkpoints = (300,)
    elif budget >= 800:
        checkpoints = (100, 150, 200, 250, 300, 400, 500, 600, 700)
    else:
        checkpoints = tuple(sorted({round(budget*f) for f in (.25, .4, .55, .7, .85)}))
    cfg = FHHetKGConfig(total_budget=budget, record_trace=record_trace, trace_checkpoints=checkpoints,
                        **FH_HETKG_V6_VARIANTS[method])
    run = FHHetKGOptimizer(prob, cfg).run(seed=seed)
    if run.total_evals != budget:
        raise ValueError(f"{method} spent {run.total_evals} evaluations, expected {budget}")
    sets = [np.unique(x, axis=0) for x in [run.recommended_x, *(s["recommended_x"] for s in run.trace)]]
    extra = dict(run.extra, basis=run.selected_basis, basis_rate=float(run.selected_basis == "spectral"),
                 n_init=int(run.n_init_evals), n_seq_explore=int(run.n_seq_explore),
                 **resolved_config(cfg),
                 recommended_p_feas=run.recommended_p_feas[
                     np.unique(run.recommended_x, axis=0, return_index=True)[1]].tolist())
    if prob_name == "Het-RZDT2":
        # Only the evaluator assigns first-coordinate regions to the recorded levels.
        extra["islands"] = {
            side: {event: min((int(t) for t in a[region] if t), default=None)
                   for event, a in extra["first_by_level"].items()}
            for side, region in (("left", slice(0, 5)), ("right", slice(78, 101)))}
    if prob_name in OOS_OFFSETS:
        rows = frozen._oos_metrics(prob, sets, n_oos, OOS_OFFSETS[prob_name] + seed)
    else:
        def physical_logvar(x):
            return run.tail_model.predict_chance(prob.normalize(x))[-1]
        rows = frozen._synthetic_metrics(prob, sets, physical_logvar)
    for row, snapshot in zip(rows, [extra, *run.trace]):
        row["u_beta_certified"] = row["u_beta"] if snapshot["n_admitted"] else 0.0
    if run.trace:
        extra["trace"] = [dict(row, evals=int(s["evals"]), n_eligible=int(s["n_eligible"]),
                               n_admitted=int(s["n_admitted"]), no_eligible_in_box=s["no_eligible_in_box"],
                               n_seq_rep=int(s["n_seq_rep"]), n_unique=int(s["n_unique"]))
                          for row, s in zip(rows[1:], run.trace)]
    return dict(problem=prob_name, budget=budget, method=method, seed=seed,
                config=resolved_config(cfg), v6_source_sha256=V6_SOURCE_SHA256, environment=environment(),
                total_evals=int(run.total_evals), n_unique_designs=int(run.n_unique_designs),
                total_physical_evals=budget + rows[0].get("oos_evals", 0),
                n_replications=int(budget - run.n_unique_designs),
                avg_decision_ms=float(run.avg_decision_ms), wall_time_sec=float(run.wall_time_sec),
                basis_rate=extra["basis_rate"], recommended_x=sets[0].tolist(), extra=extra,
                **{k: extra[k] for k in LOG_FIELDS}, **rows[0])


def _exec_item(item):
    r = run_single_experiment(item["problem"], item["budget"], item["method"], item["seed"],
                              item.get("n_oos", 1000), item.get("record_trace", False))
    return dict(r, _item_key=item["item_key"], _manifest_idx=item["idx"], _host=socket.gethostname())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--workers", type=int, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--shard-tag", default="")
    args = parser.parse_args()
    panel = json.loads(args.manifest.read_text(encoding="utf-8"))
    if panel["v6_source_sha256"] != V6_SOURCE_SHA256:
        raise ValueError("v6 source mismatch with development panel")
    if (panel["dev_seeds"] != list(DEV_SEEDS)
            or any(i["seed"] not in DEV_SEEDS for i in panel["items"])):
        raise ValueError("Only development seeds 100 through 104 are allowed")
    items = panel["items"][args.start:args.end]
    tag = args.shard_tag or f"shard_{args.start:05d}_{args.end:05d}"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    path = args.out_dir / f"{tag}.jsonl"
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    binding = shard_binding(items, V6_SOURCE_SHA256)
    expected = {item["item_key"]: item for item in items}
    done = []
    for line in content.splitlines():
        if line.strip():
            row = json.loads(line)
            key = row["_item_key"]
            validate_v6_record(row, expected[key], binding)
            done.append(key)
    failure_path = args.out_dir / f"{tag}.failures.json"
    failures = json.loads(failure_path.read_text(encoding="utf-8")) if failure_path.exists() else []
    # Failed runs may already have spent evaluations. Preserve them across resumes.
    for failure in failures:
        validate_binding(failure, expected[failure["item_key"]], binding)
    recorded = set(done) | {row["item_key"] for row in failures}
    if (not items or len(expected) != len(items) or len(items) != args.end - args.start
            or len(recorded) != len(done) + len(failures) or not recorded <= expected.keys()):
        raise ValueError(f"Manifest and checkpoint disagree for {tag}")
    receipt = args.out_dir / f"{tag}.done.json"
    summary = dict(shard=tag, start=args.start, end=args.end, completed=len(items),
                   total=len(items), **binding)
    if receipt.exists():
        if len(done) != len(items) or not matches_fields(json.loads(receipt.read_text(encoding="utf-8")), summary):
            raise ValueError(f"Incompatible completion receipt for {tag}")
        return
    pending = [item for item in items if item["item_key"] not in recorded]
    pending.sort(key=lambda item: -item.get("weight", 1.0))
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=mp.get_context("spawn")) as pool:
        futures = {pool.submit(_exec_item, item): item["item_key"] for item in pending}
        for future in as_completed(futures):
            key = futures[future]
            try:
                row = future.result()
                validate_v6_record(row, expected[key], binding)
                line = json.dumps(row, allow_nan=False)
            except Exception as exc:
                failure = dict(item_key=key, error=str(exc), traceback=traceback.format_exc(),
                               v6_source_sha256=V6_SOURCE_SHA256,
                               config=binding["variant_configs"][expected[key]["method"]])
                failures.append(failure)
                _atomic_write(failure_path, json.dumps(failures, indent=2))
                continue
            content += line + "\n"
            _atomic_write(path, content)
            done.append(key)
            print("SCHEDULEURM_PROGRESS " + json.dumps(dict(
                current=len(done), total=len(items), unit="run", shard=tag,
                elapsed_seconds=round(time.monotonic() - start, 2))), flush=True)
    if failures:
        raise RuntimeError(f"Shard {tag} had {len(failures)} failures: {failures[0]['error']}")
    summary.update(host=socket.gethostname(), elapsed_sec=round(time.monotonic() - start, 2),
                   environment=environment())
    _atomic_write(receipt, json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
