"""One-CPU RPR-HetKG development worker and checked shard reader."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import socket
import sys
import time
import traceback
import warnings

for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
from scipy.integrate import IntegrationWarning
from threadpoolctl import threadpool_limits
from s_hetmoo_v2.runner_v2 import _build_problem
from s_hetmoo_v2.voi_kg import select_bayes_optimal_frontier
from s_hetmoo_v3.runner_v3 import OOS_OFFSETS, _atomic_write, _oos_metrics, _synthetic_metrics
from s_hetmoo_v7_2.runner_v7_2 import environment, island_metrics, matches_fields, validate_cvr
from s_hetmoo_v8.optimizer_v8 import ARMS, TIMERS, RPRHetKGOptimizer, check_seed


DEV_SEEDS = (100, 101, 102, 103, 104)
V8_SOURCES = tuple(sorted(p.relative_to(ROOT).as_posix()
                          for p in (ROOT / "s_hetmoo_v8").rglob("*")
                          if p.is_file() and "__pycache__" not in p.parts))


def v8_source_sha256(hashes):
    files = {name: hashes[name] for name in V8_SOURCES}
    return hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


V8_SOURCE_SHA256 = v8_source_sha256({
    name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in V8_SOURCES})


def resolved_config(method):
    if method not in ARMS:
        raise ValueError(f"Unknown development arm {method}")
    return dict(tail_mode="SECTP" if method in ("A00", "A01") else "crossing",
                alloc_mode="scalar" if method in ("A00", "A10") else "switch",
                commit=method == "A11-Commit", n_candidates=1600, beta_risk=.25,
                horizons=[1, 2, 4, 8], polish_origins=3)


LOG_FIELDS = ("n_init", "n_seq_explore", "n_seq_rep", "n_audits", "n_audit_repeats",
              "n_admitted", "n_eligible", "no_eligible_in_box", "fallback", "fit_nonconverged_count",
              "cache_rebuilds", "support_failure_count", "admission_unresolved_count",
              "expert_logloss_G", "expert_logloss_T", "expert_logloss_agg", "w_T_final",
              "pruning_rate", "selected_basis", "wall_breakdown", "two_cover_gap",
              "two_cover_gap_frechet", "det_obj_active", "n_pruned", "n_exact_evals", "tier_pruned")


def _diagnostics(extra):
    # A forecast precedes each sequential draw, including audits and committed repeats.
    failures = 0
    for draw in extra["prequential"]:
        q1, q2 = draw["experts"]
        likelihood = (q1, q2) if draw["event"] else (1. - q1, 1. - q2)
        failures += int(not any(0. < p <= 1. for p in likelihood))
    admissions = [j["p"] for j in extra["per_decision"]] + extra["terminal_pi"]
    total = extra["n_exact_evals"] + extra["n_pruned"]
    return dict(cache_rebuilds=len(extra["cache_fallbacks"]), support_failure_count=failures,
                admission_unresolved_count=sum(not 0. <= p <= 1. for p in admissions),
                fit_nonconverged_count=sum(not f["converged"] for f in extra["tail_fits"]),
                pruning_rate=extra["n_pruned"] / total if total else 0.)


def _score_report(prob, x, metrics, admitted):
    """Use the historical strict physical HV on operations and HV ratio on synthetic cells."""
    ops = prob.name in OOS_OFFSETS
    n = metrics["n_rec"]
    violations = n - metrics["n_feas_strict" if ops else "n_feas"]
    hv = metrics["oos_hv_strict" if ops else "hv_ratio"]
    cvr = violations / n if n else 1.
    metrics.update(hv=hv, cvr=cvr, n_oos_viol=violations, n_viol=violations,
                   u_beta_certified=metrics["u_beta"] if admitted else 0.)
    if ops:
        metrics.update(true_hv=hv, oos_cvr_strict=cvr)
    metrics.update(island_metrics(prob, x, []))
    return dict(recommended_x=x.tolist(), n_admitted=admitted, fallback=not admitted,
                **{k: metrics[k] for k in ("hv", "cvr", "u_beta", "u_beta_certified", "n_rec",
                                            "n_oos_viol", "n_viol", "both_islands")})


@threadpool_limits.wrap(limits=1, user_api="blas")
def run_single_experiment(prob_name: str, budget: int, method: str, seed: int,
                          n_oos: int = 1000, offline_rescore_parent_selector: bool = True) -> dict:
    """Hold the paid archive, posterior, safeguard and physical reference fixed across selectors."""
    check_seed(seed)
    seed = int(seed)
    config = resolved_config(method)
    if n_oos != 1000:
        raise ValueError("Development evaluation requires 1000 held-out draws per design")
    prob = _build_problem(prob_name)
    opt = RPRHetKGOptimizer(prob, method, budget)
    with warnings.catch_warnings():
        warnings.simplefilter("error", IntegrationWarning)
        run = opt.run(seed)
    if run.total_evals != budget:
        raise ValueError(f"{method} spent {run.total_evals} evaluations, expected {budget}")
    state = opt.terminal_state
    x, order = np.unique(run.recommended_x, axis=0, return_index=True)
    sets = [x]
    extra = dict(run.extra, **config, basis=run.selected_basis, selected_basis=run.selected_basis,
                 basis_rate=float(run.selected_basis == "spectral"),
                 terminal_f=state.f.tolist(), terminal_pi=state.p.tolist(),
                 recommended_p_feas=run.recommended_pi[order].tolist())
    extra.update(_diagnostics(extra))
    if config["tail_mode"] == "SECTP":
        # Only the crossing model fits and scores two distinct experts.
        extra.update(expert_logloss_G=None, expert_logloss_T=None, expert_logloss_agg=None,
                     w_T_final=None)
    if offline_rescore_parent_selector:
        ids, _ = select_bayes_optimal_frontier(state.f, state.p, beta_risk=opt.cfg.beta_risk,
                                               ref_pt=(1., 1.))
        # Both reporters use the same safest-site rule when the admission set is empty.
        if not len(ids) and not extra["fallback"]:
            raise ValueError("Legacy selector missed an eligible two-cover site")
        sets.append(np.unique(state.x[ids], axis=0) if len(ids) else x)
    # The frozen v7.2 evaluator calls these v3 routines. One paired OOS stream is
    # used for each distinct design in the union, after both reports are fixed.
    if prob_name in OOS_OFFSETS:
        rows = _oos_metrics(prob, sets, n_oos, OOS_OFFSETS[prob_name] + seed)
    else:
        rows = _synthetic_metrics(prob, sets, lambda a: run.models[2].predict_log_var(prob.normalize(a))[0])
    live = _score_report(prob, x, rows[0], extra["n_admitted"])
    extra["both_islands"] = live["both_islands"]
    offline = None
    if offline_rescore_parent_selector:
        offline = dict(two_cover=live, parent=_score_report(prob, sets[1], rows[1], len(ids)))
    wall = run.wall_time_sec
    return dict(problem=prob_name, budget=budget, method=method, seed=seed,
                config=config, v8_source_sha256=V8_SOURCE_SHA256, environment=environment(),
                total_evals=run.total_evals, n_unique_designs=run.n_unique_designs,
                total_physical_evals=budget + rows[0].get("oos_evals", 0),
                n_replications=budget - run.n_unique_designs,
                avg_decision_ms=1000*(wall-extra["wall_breakdown"]["simulation"])/max(1, budget-run.n_init_evals),
                wall_time_sec=wall, basis_rate=extra["basis_rate"], recommended_x=x.tolist(),
                offline_rescore_parent_selector=offline, extra=extra,
                **{k: extra[k] for k in LOG_FIELDS}, **rows[0])


def _validate_calendar(row):
    extra, budget = row["extra"], row["budget"]
    initial = extra["init_coords"]
    sites = {tuple(x): i for i, x in enumerate(initial)}
    m0, start = len(sites), extra["n_init"]
    anchors = extra["anchors"]
    if (len(initial) != m0 or m0 != extra["n_init_unique"] or start != m0 + 6
            or len(anchors) != 6 or len(set(anchors)) != 6 or not set(anchors) <= set(range(m0))):
        raise ValueError("Initial design or pure-error pairs disagree with the calendar")
    audits = extra["audit_events"]
    dates = [start + k*k for k in range(5, math.isqrt(budget-start)+1)]
    if [e["step"] for e in audits] != dates or len(dates) != row["n_audits"]:
        raise ValueError("Scheduled audits disagree with the calendar")
    jobs = extra["per_decision"]
    step = start + 1
    for event in sorted([*jobs, *audits], key=lambda e: e["step"]):
        if event["step"] != step:
            raise ValueError("Gap or overlap in paid calendar")
        x = tuple(event["x"])
        site = sites.get(x)
        sites.setdefault(x, len(sites))
        if step in dates:
            if event["is_repeat"] is not (site is not None):
                raise ValueError("Audit repeat flag disagrees with paid history")
            step += 1
        else:
            limit = min((a for a in dates if a > step), default=budget+1) - step
            b = event["b"]
            if (event["paid_id"] != site or event["horizon_limit"] != limit
                    or b not in (1, 2, 4, 8) or b > limit or event["n_origins"] != 3
                    or event["delivered"] != (b if row["method"] == "A11-Commit" else 1)):
                raise ValueError("Paid site, origins, horizon or delivery mismatch")
            step += event["delivered"]
    m = len(sites)
    fits = list(range(start, budget+1)) if row["config"]["tail_mode"] == "crossing" else []
    if (step != budget + 1 or row["total_evals"] != budget or row["n_unique_designs"] != m
            or row["n_replications"] != budget-m or row["n_seq_explore"] != m-m0
            or row["n_seq_rep"] != budget-start-(m-m0)
            or row["n_audit_repeats"] != sum(e["is_repeat"] for e in audits)
            or [t["spent"] for t in extra["tail_fits"]] != fits
            or [d["step"] for d in extra["prequential"]] != list(range(start+1, budget+1))):
        raise ValueError("Draw, replication, fit or prediction counts disagree")
    return sites


def _check_environment(record):
    env = record["environment"]
    if (not all(env[k] for k in ("python", "numpy", "scipy", "cpu", "blas"))
            or any(lib["num_threads"] != 1 for lib in env["blas"])):
        raise ValueError("Expected a single BLAS thread")


def validate_v8_record(row, item):
    check_seed(item["seed"])
    check_seed(row["seed"])
    extra = row["extra"]
    if (not matches_fields(row, {k: item[k] for k in ("problem", "budget", "method", "seed")})
            or row["_manifest_idx"] != item["idx"] or row["_item_key"] != item["item_key"]
            or row["v8_source_sha256"] != V8_SOURCE_SHA256
            or not matches_fields(row, dict(config=resolved_config(item["method"])))
            or not matches_fields(extra, row["config"])):
        raise ValueError("Run identity, source or variant mismatch")
    _check_environment(row)
    if (not matches_fields(extra, {k: row[k] for k in LOG_FIELDS})
            or not matches_fields(row, _diagnostics(extra))
            or not all(0. <= row["wall_breakdown"][k] < math.inf for k in TIMERS)
            or not math.isclose(sum(row["wall_breakdown"].values()), row["wall_time_sec"], rel_tol=1.e-12)
            or row["wall_time_sec"] <= 0.):
        raise ValueError("Diagnostics or timers disagree")
    sites = _validate_calendar(row)
    validate_cvr(row)
    f, p = np.asarray(extra["terminal_f"]), np.asarray(extra["terminal_pi"])
    if f.shape != (len(sites), 2) or p.shape != (len(sites),) or not np.isfinite(f).all():
        raise ValueError("Missing terminal archive fields")
    eligible = set(np.flatnonzero((p >= .75) & (f < 1.).all(axis=1)))
    if (len(eligible) != row["n_eligible"] or row["no_eligible_in_box"] != (not eligible)
            or row["n_admitted"] != len(extra["report_ids"])
            or not row["fallback"] and set(extra["report_ids"]) != {sites[tuple(x)] for x in row["recommended_x"]}):
        raise ValueError("Admission counts or site IDs disagree with the terminal archive")
    if row["hv"] != row["oos_hv_strict" if row["problem"] in OOS_OFFSETS else "hv_ratio"]:
        raise ValueError("Wrong physical or normalized hypervolume")
    reports = row["offline_rescore_parent_selector"]
    if not reports or not matches_fields(row, reports["two_cover"]):
        raise ValueError("Offline two-cover report disagrees with live return")
    union = set()
    for report in (row, reports["parent"]):
        xs = set(map(tuple, report["recommended_x"]))
        union.update(xs)
        n, v = report["n_rec"], report["n_oos_viol"]
        if (not xs <= sites.keys() or len(xs) != n or n != max(1, report["n_admitted"])
                or report["n_admitted"] and not {sites[x] for x in xs} <= eligible
                or report["fallback"] is not (report["n_admitted"] == 0)
                or not 0 <= v <= n or v != report["n_viol"] or report["cvr"] != v/n
                or report["u_beta_certified"] != (0. if report["fallback"] else report["u_beta"])
                or not all(math.isfinite(report[k]) for k in ("hv", "u_beta"))
                or row["problem"] == "Het-RZDT2" and type(report["both_islands"]) is not bool):
            raise ValueError("Invalid terminal report, CVR or fallback utility")
    physical = row["budget"]
    if row["problem"] in OOS_OFFSETS:
        if (row["n_oos"] != item["n_oos"] or row["oos_evals"] != 1000*len(union)
                or row["oos_final_evals"] != 1000*row["n_rec"]):
            raise ValueError("OOS count disagrees with union of terminal reports")
        physical += row["oos_evals"]
    if physical != row["total_physical_evals"]:
        raise ValueError("Physical evaluation count mismatch")


def shard_range(panel, shard_index, num_shards):
    n = len(panel["items"])
    if not 0 <= shard_index < num_shards <= n:
        raise ValueError("Invalid shard number or width")
    q, r = divmod(n, num_shards)
    start = q*shard_index + min(shard_index, r)
    return start, start + q + int(shard_index < r)


def shard_tag(panel, shard_index, num_shards):
    start, end = shard_range(panel, shard_index, num_shards)
    return f"shard_{start:05d}_{end:05d}"


def read_shard(panel, shard_index, num_shards, out_dir, *, resume=False):
    """Require a complete receipt for analysis. A resume can use verified partial rows."""
    for seed in panel.get("dev_seeds", ()):
        check_seed(seed)
    for item in panel["items"]:
        check_seed(item["seed"])
    tag = shard_tag(panel, shard_index, num_shards)
    start, end = shard_range(panel, shard_index, num_shards)
    items = panel["items"][start:end]
    summary = dict(shard=tag, start=start, end=end, completed=len(items), total=len(items),
                   v8_source_sha256=V8_SOURCE_SHA256,
                   variant_configs={i["method"]: resolved_config(i["method"]) for i in items})
    path, done = out_dir / f"{tag}.jsonl", out_dir / f"{tag}.done.json"
    failure = out_dir / f"{tag}.failures.json"
    if failure.exists():
        raise ValueError(f"Preserved failed run in {failure}")
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    rows = [json.loads(line) for line in content.splitlines() if line.strip()]
    if len(rows) > len(items):
        raise ValueError(f"Extra rows in {tag}")
    for row, item in zip(rows, items):
        validate_v8_record(row, item)
    if done.exists() or not resume:
        receipt = json.loads(done.read_text(encoding="utf-8"))
        if len(rows) != len(items) or not matches_fields(receipt, summary):
            raise ValueError(f"Incomplete or inconsistent receipt for {tag}")
        _check_environment(receipt)
    if resume and not done.exists():
        started = time.monotonic()
        for item in items[len(rows):]:
            try:
                row = run_single_experiment(item["problem"], item["budget"], item["method"], item["seed"])
                row.update(_item_key=item["item_key"], _manifest_idx=item["idx"], _host=socket.gethostname())
                validate_v8_record(row, item)
                content += json.dumps(row, allow_nan=False) + "\n"
                _atomic_write(path, content)
            except Exception as exc:
                failed = dict(item_key=item["item_key"], error=str(exc), traceback=traceback.format_exc(),
                              config=summary["variant_configs"][item["method"]], v8_source_sha256=V8_SOURCE_SHA256)
                _atomic_write(failure, json.dumps([failed], indent=2))
                raise
            rows.append(row)
            print("SCHEDULEURM_PROGRESS " + json.dumps(dict(current=len(rows), total=len(items),
                  unit="run", shard=tag, elapsed_seconds=round(time.monotonic()-started, 2))), flush=True)
        summary.update(host=socket.gethostname(), environment=environment(),
                       elapsed_sec=round(time.monotonic()-started, 2))
        _atomic_write(done, json.dumps(summary, indent=2))
    return rows


def main(argv=None):
    from cluster.rpr_hetkg_v8_dev_20261228.build_v8_stageA1_pilot import load_panel

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--shard-index", type=int, default=0)
    parser.add_argument("--num-shards", type=int, default=1)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--verify-only", action="store_true",
                        help="Check inputs only, or verify the completed shard when --out-dir is supplied")
    args = parser.parse_args(argv)
    panel = load_panel(args.manifest)
    tag = shard_tag(panel, args.shard_index, args.num_shards)
    if args.out_dir is None:
        if not args.verify_only:
            parser.error("--out-dir is required for a run")
        print(f"Verified {tag} inputs and v8 source {V8_SOURCE_SHA256}")
        return
    if not args.verify_only:
        args.out_dir.mkdir(parents=True, exist_ok=True)
    rows = read_shard(panel, args.shard_index, args.num_shards, args.out_dir, resume=not args.verify_only)
    print(f"Verified {tag} with {len(rows)} results")


if __name__ == "__main__":
    main()
