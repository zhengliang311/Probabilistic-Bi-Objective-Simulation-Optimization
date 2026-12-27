"""Single-threaded FH-HetKG development workers with paired terminal evaluation."""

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
from s_hetmoo_v7_2.optimizer_v7_2 import (
    FH_HETKG_V72_VARIANTS, FHHetKGConfig, FHHetKGOptimizer, check_seed as optimizer_check_seed,
)


DEV_SEEDS = [100, 101, 102, 103, 104]


def check_seed(seed):
    optimizer_check_seed(seed)
    if int(seed) not in DEV_SEEDS:
        raise ValueError("Only seeds 100 through 104 are permitted in the development worker")


TIMERS = ("rebuild", "kernel_opt", "var_fit", "tail_fit", "candidate_pred", "scenario_build",
          "allocation", "online_update", "simulation", "terminal")
RESPONSE_FIELDS = ("trend_ntrend", "trend_info_R_b", "link_sat_low_count",
                   "link_sat_high_count", "link_prox_count")
LOG_FIELDS = ("tau_eta3", "prequential_D_var3", "prequential_D_tail", "basis_locked",
              "basis_delta_pred", "basis_new_sites_count", "n_seq_rep", "n_eligible", "n_admitted",
              "no_eligible_in_box", "two_cover_gap", "two_cover_gap_frechet",
              "two_cover_gap_frechet_opt", "lp_dual_gap_mean", "fit_nonconverged_count",
              "first_eligible_step", "reserved_block_hist", "committed_block_hist",
              "delivered_block_hist", "released_capacity_total", "early_abandon_count",
              "omission_bound_mean", "lp_upper_gap_mean", "global_lp_gap_mean",
              "stopping_lp_gap_mean", "unqualified_interior_count",
              "selected_fit_nonconverged_count", "fixed_fallback_count",
              "linear_out_of_support_count", "admission_unresolved_count",
              "deployed_loss_sum", "null_var",
              "tail_switch_count", "active_tail_final", "inference_exception_count",
              "entry_count", "exit_count", "lambda_final", "lambda_history", "det_obj_active",
              "episode_len_hist", "support_failure_count", "rebuild_interrupt_count",
              "H_horizon_mode", "anchor_mode",
              "w_T_final", "w_T_history", "expert_logloss_G", "expert_logloss_T",
              "expert_logloss_agg", "copula_rho_final", "copula_logscore_gain", "price_residual_max",
              "dinkelbach_iters_mean", "rate_mean", "scenario_root_agreement", "scenario_stability",
              "left_last_lost_step", "left_retained", "expected_oos_pass_prob_mean",
              "wall_breakdown", "n_audits", "n_audit_repeats", *RESPONSE_FIELDS)
CONFIG_FIELDS = ("tail_mode", "alloc_mode", "screen_mode", "anchor_mode", "use_heteroscedastic", "use_tail_gp",
                 "allow_replication", "allow_spectral_basis", "horizon_mode", "n_candidates", "beta_risk",
                 "payoff", "pricing", "single_obj2_sign", "force_one_draw", "n_scenarios", "obs_code",
                 "fit_copula", "scenario_audit")


@threadpool_limits.wrap(limits=1, user_api="blas")
def environment():
    model = platform.processor() or platform.machine()
    if sys.platform.startswith("linux"):
        with open("/proc/cpuinfo", encoding="utf-8") as stream:
            model = next((line.split(":", 1)[1].strip() for line in stream
                          if line.startswith("model name")), model)
    cpu = dict(model=model, machine=platform.machine(), logical_cpus=os.cpu_count(),
               affinity=len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None)
    libs = [library for library in threadpool_info() if library["user_api"] == "blas"]
    return dict(python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                cpu=cpu, blas=libs, platform=platform.platform())


V72_SOURCES = tuple(f"s_hetmoo_v7_2/{name}.py" for name in (
    "__init__", "surrogate_v7_2", "allocation_v7_2", "optimizer_v7_2", "runner_v7_2", "test_fh_hetkg_v7_2"))


def v72_source_sha256(hashes):
    """Bind the exact six runtime and test files to every run and receipt."""
    files = {name: hashes[name] for name in V72_SOURCES}
    return hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


V72_SOURCE_SHA256 = v72_source_sha256({
    name: hashlib.sha256((Path(__file__).resolve().parents[1] / name).read_bytes()).hexdigest()
    for name in V72_SOURCES})


def resolved_config(cfg):
    return {key: getattr(cfg, key) for key in CONFIG_FIELDS}


def shard_binding(items, source_sha256):
    for item in items:
        check_seed(item["seed"])
    methods = sorted({item["method"] for item in items})
    configs = {m: resolved_config(FHHetKGConfig(**FH_HETKG_V72_VARIANTS[m])) for m in methods}
    return dict(v72_source_sha256=source_sha256, variant_configs=configs)


def matches_fields(record, expected):
    # JSON comparison distinguishes a boolean config switch from the integer 0 or 1.
    return isinstance(record, dict) and all(
        k in record and json.dumps(record[k], sort_keys=True) == json.dumps(v, sort_keys=True)
        for k, v in expected.items())


def validate_binding(row, item, binding):
    if (row.get("v72_source_sha256") != binding["v72_source_sha256"]
            or binding["v72_source_sha256"] != V72_SOURCE_SHA256):
        raise ValueError("v7.2 source mismatch")
    expected = binding["variant_configs"][item["method"]]
    if not matches_fields(row, {"config": expected}):
        raise ValueError("variant config mismatch")


def validate_budget(row):
    """Check the search and held-out evaluation totals shared by all methods."""
    budget = row["budget"]
    unique, repeats = row["n_unique_designs"], row["n_replications"]
    oos = row["oos_evals"] if row["problem"] in OOS_OFFSETS else 0
    physical = row["total_physical_evals"]
    if (any(type(n) is not int for n in (budget, unique, repeats, oos, physical))
            or row["total_evals"] != budget or not 1 <= unique <= budget
            or not 0 <= repeats <= budget or unique + repeats != budget
            or oos < 0 or physical != budget + oos):
        raise ValueError("inconsistent design, replication or physical evaluation counts")
    if row["problem"] in OOS_OFFSETS:
        draws, final = row["n_oos"], row["oos_final_evals"]
        if (type(draws) is not int or draws <= 0 or type(final) is not int
                or final != row["n_rec"] * draws or oos < final):
            raise ValueError("inconsistent final OOS evaluation count")
        trace = row["extra"].get("trace", ())
        expected = final
        if trace:
            # The frozen evaluator shares one held-out stream per distinct design.
            designs = set(map(tuple, row["recommended_x"]))
            for snapshot in trace:
                if "recommended_x" not in snapshot:
                    raise ValueError("missing recommendations for OOS evaluation")
                designs.update(map(tuple, snapshot["recommended_x"]))
            expected = len(designs) * draws
        if oos != expected:
            raise ValueError("OOS evaluations disagree with the union of recommended designs")


def validate_accounting(row):
    """Reconstruct paid site IDs and repeats in physical draw order."""
    validate_budget(row)
    extra, cfg, budget = row["extra"], row["config"], row["budget"]
    jobs, t0 = extra["per_decision"], extra["n_init"]
    initial, events = extra.get("init_coords"), extra.get("audit_events")
    m0 = extra["n_init_unique"]
    if (not initial or events is None or type(t0) is not int or type(m0) is not int
            or len(initial) != m0 or not 1 <= m0 <= t0 <= budget):
        raise ValueError("missing or inconsistent initial and audit history")

    sites, paid_coords = {}, {}
    dim = len(initial[0])

    def coordinate(x):
        if not dim or len(x) != dim or any(type(v) is not int for v in x):
            raise ValueError("invalid lattice coordinate")
        return np.asarray(x, dtype=int).tobytes()

    def visit(x, step):
        key = coordinate(x)
        repeat = key in sites
        paid_coords.setdefault(key, step)
        return sites.setdefault(key, len(sites)), repeat

    for step, x in enumerate(initial, 1):
        if visit(x, step)[1]:
            raise ValueError("duplicate initial coordinate")
    audits = {t0 + k*k for k in range(5, math.isqrt(budget - t0) + 1)}
    lock, mode = extra["basis_lock_step"], cfg["alloc_mode"]
    geometric = cfg["payoff"] == "geometric" and cfg["pricing"] != "rate"
    if "allow_spectral_basis" in cfg:
        cut = min(budget // 3, t0 + 2*m0)
        contest = cfg["allow_spectral_basis"] and dim >= 8 and m0 < cut
        if lock != (cut if contest else None):
            raise ValueError("basis deadline differs from the calendar")
    if len(events) != len(audits):
        raise ValueError("missing or unexpected scheduled audit")
    cursor = t0 + 1
    audit_reps = reps = n_audits = n_jobs = 0
    while cursor <= budget:
        if cursor in audits:
            event = events[n_audits]
            _, repeat = visit(event["x"], cursor)
            if event["step"] != cursor or event["is_repeat"] is not repeat:
                raise ValueError("audit date or first-visit flag mismatch")
            n_audits += 1
            audit_reps += repeat
            reps += repeat
            cursor += 1
            continue
        if n_jobs == len(jobs):
            raise ValueError("missing delivered episode")
        job = jobs[n_jobs]
        n_jobs += 1
        site, repeat = visit(job["x"], cursor)
        if (type(job["site_id"]) is not int or job["site_id"] != site
                or job["kind"] != ("replicate" if repeat else "open")
                or (job["exploration_tie"] and repeat)):
            raise ValueError("episode disagrees with the site ID, coordinate or first visit")
        end = min((a - 1 for a in audits if a > cursor), default=budget)
        if lock is not None and cursor <= lock:
            end = min(end, lock)
        h, H = job["h"], job["H"]
        duration = 1 if mode == "fixed_stage" or not cfg["allow_replication"] else min(8, end - cursor + 1)
        r, b = job["reserved"], job["delivered"]
        if (any(type(job[k]) is not int for k in ("h", "H", "reserved", "committed",
                                                   "delivered", "released", "static_block", "step"))
                or job["step"] != cursor or h != duration or H != h
                or not 1 <= b <= r <= h or job["committed"] != b or job["released"] != r - b
                or not 0 <= job["static_block"] <= h or len(job["bins"]) != b
                or any(type(z) is not int or z not in range(4) for z in job["bins"])
                or (geometric and not 0 <= job["lp_upper_gap"] <= job["global_lp_gap"] < math.inf)
                or (not geometric and any(job[key] is not None for key in
                                           ("lp_upper_gap", "global_lp_gap", "omission_bound")))):
            raise ValueError("invalid horizon, reservation, delivery or LP certificate")
        if any(type(job[k]) is not bool for k in ("support_failure", "rebuild_interrupt", "exploration_tie")):
            raise ValueError("invalid episode flag")
        if job.get("sign_active"):
            if (not cfg["single_obj2_sign"] or mode != "stopping" or job["exploration_tie"]
                    or type(job.get("first_sign")) is not int or job["first_sign"] not in (0, 1)):
                raise ValueError("missing first-draw sign branch")
        elif job.get("first_sign") is not None:
            raise ValueError("unexpected sign branch")
        adaptive = mode == "stopping"
        reservation = h if adaptive else max(1, job["static_block"])
        if r != (1 if cfg["force_one_draw"] or job["exploration_tie"] else reservation):
            raise ValueError("reservation differs from the selected plan")
        if not adaptive and not (job["support_failure"] or job["rebuild_interrupt"]) and b != r:
            raise ValueError("incomplete committed delivery without interruption")
        reps += b - int(not repeat)
        cursor += b
    if n_jobs != len(jobs) or cursor != budget + 1:
        raise ValueError("extra episodes or payment beyond the budget")
    for snapshot in (row, *extra.get("trace", ())):
        step = budget if snapshot is row else snapshot["evals"]
        xs = snapshot["recommended_x"]
        keys = {coordinate(x) for x in xs}
        if (len(keys) != len(xs) or len(keys) != snapshot["n_rec"]
                or any(paid_coords.get(key, math.inf) > step for key in keys)):
            raise ValueError("recommendations must identify distinct sites paid by the reporting step")
    expected = dict(n_seq_rep=reps, n_audits=n_audits, n_audit_repeats=audit_reps,
                    released_capacity_total=sum(j["released"] for j in jobs))
    if (len(sites) != row["n_unique_designs"] or t0 - m0 + reps != row["n_replications"]
            or not matches_fields(extra, dict(expected, n_seq_explore=len(sites) - m0))
            or not matches_fields(row, expected)
            or (not cfg["allow_replication"] and row["n_replications"])):
        raise ValueError("site, repeat, audit or release counts disagree with the paid calendar")
    if "decision_trace" in extra:
        trace = extra["decision_trace"]
        calendar = sorted([*jobs, *events], key=lambda event: event["step"])
        if len(trace) != len(calendar):
            raise ValueError("decision trace differs from the paid calendar")
        for action, event in zip(trace, calendar):
            step, draws = event["step"], action["draws"]
            if (action["step"] != step or action["x"] != event["x"]
                    or action["action"] != event.get("kind", "audit")
                    or any(type(action.get(k + "_block")) is not int
                           or action[k + "_block"] != len(draws) or len(draws) != event.get(k, 1)
                           for k in ("committed", "delivered"))
                    or any(d["rebuild"] for d in draws[:-1])
                    or any(d["step"] != step + k or d["x"] != event["x"]
                           for k, d in enumerate(draws))
                    or ((event.get("rebuild_interrupt") or event.get("support_failure"))
                        and not draws[-1]["rebuild"])):
                raise ValueError("draw trace contradicts a delivery or interruption")
    for key in ("omission_bound", "lp_upper_gap", "global_lp_gap"):
        for data in (row, extra):
            observed = data[key + "_mean"]
            if geometric and jobs:
                expected_mean = float(np.mean([j[key] for j in jobs]))
                if not math.isclose(observed, expected_mean, abs_tol=1e-12, rel_tol=1e-12):
                    raise ValueError(f"mean {key} disagrees with decisions")
            elif observed is not None:
                raise ValueError(f"unavailable {key} reported as a certificate")
    for name in ("reserved", "committed", "delivered", "episode_len"):
        key = name + ("_hist" if name == "episode_len" else "_block_hist")
        counts = dict(Counter(j["delivered" if name == "episode_len" else name] for j in jobs))
        if any(counts != {int(k): v for k, v in d[key].items()} for d in (row, extra)):
            raise ValueError(f"{name} histogram disagrees with decisions")
    for event in ("support_failure", "rebuild_interrupt"):
        count = sum(j[event] for j in jobs)
        if any(count != d[event + "_count"] for d in (row, extra)):
            raise ValueError(f"{event} count disagrees with decisions")


def validate_v72_record(row, item, binding):
    check_seed(item["seed"])
    check_seed(row["seed"])
    if (any(row[k] != item[k] for k in ("problem", "budget", "method", "seed"))
            or row["_manifest_idx"] != item["idx"] or row["_item_key"] != item["item_key"]):
        raise ValueError("run identity or budget mismatch")
    validate_binding(row, item, binding)
    if (not matches_fields(row["extra"], row["config"])
            or row["H_horizon_mode"] != row["config"]["horizon_mode"]
            or row["anchor_mode"] != row["config"]["anchor_mode"]):
        raise ValueError("variant config mismatch")
    validate_accounting(row)
    validate_cvr(row)
    checkpoints = [s["evals"] for s in row["extra"].get("trace", ())]
    expected = [s for s in _checkpoints(row["budget"]) if row["extra"]["n_init"] <= s < row["budget"]]
    if (checkpoints != (expected if item.get("record_trace", False) else [])
            or row["problem"] in OOS_OFFSETS and row["n_oos"] != item.get("n_oos", 1000)):
        raise ValueError("evaluation protocol mismatch")
    history = row["w_T_history"]
    if (not history or history[-1] != row["w_T_final"] or not all(0 <= x <= 1 for x in history)
            or (not row["config"]["use_tail_gp"] and any(history))
            or len(row["det_obj_active"]) != 2 or not all(type(x) is bool for x in row["det_obj_active"])
            or not matches_fields(row["extra"], {k: row[k] for k in LOG_FIELDS})):
        raise ValueError("inconsistent deployment history or diagnostics")
    if (not all(0 <= row["wall_breakdown"][k] < math.inf for k in TIMERS)
            or not math.isclose(sum(row["wall_breakdown"].values()), row["wall_time_sec"], rel_tol=1e-12)
            or not 0 <= row["expected_oos_pass_prob_mean"] <= 1
            or not -.95 <= row["copula_rho_final"] <= .95
            or not row["config"]["fit_copula"] and row["copula_rho_final"] != 0.):
        raise ValueError("invalid timer, calibration or copula estimate")
    audits = row["scenario_stability"]
    if (any(a["agree"] is not (a["root32"] == a["root64"]) for a in audits)
            or row["scenario_root_agreement"] != (sum(a["agree"] for a in audits) / len(audits)
                                                  if audits else None)):
        raise ValueError("scenario agreement disagrees with recorded milestone decisions")
    if (not 0 <= row["two_cover_gap_frechet"] < math.inf
            or any(r["u_beta_certified"] != (r["u_beta"] if r["n_admitted"] else 0.)
                   for r in (row, *row["extra"].get("trace", ())))):
        raise ValueError("invalid returned-path gap or certified utility")


def validate_cvr(row):
    feasible = row["n_feas_strict" if row["problem"] in OOS_OFFSETS else "n_feas"]
    n, violations = row["n_rec"], row["n_oos_viol"]
    if (any(type(x) is not int for x in (n, feasible, violations))
            or n != len(row["recommended_x"]) or not 0 <= violations <= n or n - violations != feasible):
        raise ValueError("inconsistent recommendation and violation counts")
    if row["problem"] in OOS_OFFSETS:
        # Both frozen operational problems use the same strict chance constraint.
        probabilities = np.asarray(row["oos_viol_probs"], dtype=float)
        if (probabilities.shape != (n,) or not np.all((0 <= probabilities) & (probabilities <= 1))
                or np.count_nonzero(probabilities <= 0.05) != feasible
                or not math.isclose(row["oos_cvr_strict"], violations / n if n else 1.,
                                    rel_tol=0., abs_tol=1e-12)):
            raise ValueError("strict feasibility or CVR disagrees with OOS violation probabilities")


def island_metrics(prob, recommended_x, history):
    """Assign regions only after search, from gaps in the analytic reference front.

    Admission history and strict feasibility on the final physical front are
    different events. A safest-design fallback does not count as a retained admission.
    """
    result = dict(left_last_lost_step=None, left_retained=None, both_islands=None)
    # The two operational problems inherit the synthetic base method,
    # but only their held-out simulator supplies an evaluation front.
    if hasattr(prob, "evaluate_oos") or not hasattr(prob, "reference_front"):
        return result
    levels = np.unique(prob.reference_front()[0][:, 0])
    gaps = np.flatnonzero(np.diff(levels) > 1)
    if len(gaps) != 1:
        return result
    left, right = (set(group) for group in np.split(levels, gaps + 1))
    present = False
    for step, xs in history:
        now = not left.isdisjoint(xs)
        if present and not now:
            result["left_last_lost_step"] = int(step)
        present = now
    result["left_retained"] = present if history else None
    x = np.asarray(recommended_x, dtype=int).reshape(-1, prob.dim)
    f = prob.true_means(x)[:, :2]
    ok = prob.is_truly_feasible(x) & np.all(f < prob.hv_ref, axis=1)
    kept = x[ok, 0][frozen.pareto_nondominated_mask(f[ok])]
    result["both_islands"] = bool(left.intersection(kept) and right.intersection(kept))
    return result


def _checkpoints(budget):
    if budget == 500:
        return (300,)
    if budget >= 800:
        return (100, 150, 200, 250, 300, 400, 500, 600, 700)
    return tuple(sorted({round(budget*f) for f in (.25, .4, .55, .7, .85)}))


@threadpool_limits.wrap(limits=1, user_api="blas")
def run_single_experiment(prob_name: str, budget: int, method: str, seed: int,
                          n_oos: int = 1000, record_trace: bool = False) -> dict:
    """Access hidden truth and the paired held-out stream only after terminal selection."""
    check_seed(seed)
    seed = int(seed)
    prob = _build_problem(prob_name)
    cfg = FHHetKGConfig(total_budget=budget, record_trace=record_trace, trace_checkpoints=_checkpoints(budget),
                        **FH_HETKG_V72_VARIANTS[method])
    run = FHHetKGOptimizer(prob, cfg).run(seed=seed)
    if run.total_evals != budget:
        raise ValueError(f"{method} spent {run.total_evals} evaluations, expected {budget}")
    report, order = np.unique(run.recommended_x, axis=0, return_index=True)
    sets = [report, *(np.unique(s["recommended_x"], axis=0) for s in run.trace)]
    extra = dict(run.extra, basis=run.selected_basis, basis_rate=float(run.selected_basis == "spectral"),
                 n_init=int(run.n_init_evals), n_seq_explore=int(run.n_seq_explore),
                 **resolved_config(cfg),
                 recommended_p_feas=run.recommended_p_feas[order].tolist())
    pass_probs = np.asarray(extra["expected_oos_pass_prob"])[order]
    if n_oos != 1000:
        from s_hetmoo_v7_2.optimizer_v7_2 import expected_oos_pass
        pass_probs = expected_oos_pass(run.models, prob.normalize(report), prob.alpha, n_oos)
    extra.update(expected_oos_pass_prob_mean=float(pass_probs.mean()), expected_oos_pass_prob=pass_probs.tolist())
    if prob_name in OOS_OFFSETS:
        rows = frozen._oos_metrics(prob, sets, n_oos, OOS_OFFSETS[prob_name] + seed)
    else:
        def physical_logvar(x):
            return run.tail_model.predict_chance(prob.normalize(x))[-1]
        rows = frozen._synthetic_metrics(prob, sets, physical_logvar)
    extra.update(island_metrics(prob, sets[0], extra["admitted_levels_history"]))
    for row, snapshot in zip(rows, [extra, *run.trace]):
        row["n_oos_viol"] = row["n_rec"] - row["n_feas_strict" if prob_name in OOS_OFFSETS else "n_feas"]
        row["u_beta_certified"] = row["u_beta"] if snapshot["n_admitted"] else 0.0
    if run.trace:
        extra["trace"] = [dict(row, recommended_x=x.tolist(), evals=int(s["evals"]), n_eligible=int(s["n_eligible"]),
                               n_admitted=int(s["n_admitted"]), no_eligible_in_box=s["no_eligible_in_box"],
                               n_seq_rep=int(s["n_seq_rep"]), n_unique=int(s["n_unique"]))
                          for row, x, s in zip(rows[1:], sets[1:], run.trace)]
    return dict(problem=prob_name, budget=budget, method=method, seed=seed,
                config=resolved_config(cfg), v72_source_sha256=V72_SOURCE_SHA256, environment=environment(),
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
    if panel["v72_source_sha256"] != V72_SOURCE_SHA256:
        raise ValueError("v7.2 source mismatch with development panel")
    for seed in panel["dev_seeds"]:
        check_seed(seed)
    for item in panel["items"]:
        check_seed(item["seed"])
    if panel["dev_seeds"] != list(DEV_SEEDS) or not 0 <= args.start < args.end <= len(panel["items"]):
        raise ValueError("Invalid development seed list or shard range")
    from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_dev_pilot as dev
    dev.validate_panel(panel)
    dev.verify_dependencies()
    items = panel["items"][args.start:args.end]
    tag = args.shard_tag or f"shard_{args.start:05d}_{args.end:05d}"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    path = args.out_dir / f"{tag}.jsonl"
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    binding = shard_binding(items, V72_SOURCE_SHA256)
    expected = {item["item_key"]: item for item in items}
    done = []
    for line in content.splitlines():
        if line.strip():
            row = json.loads(line)
            key = row["_item_key"]
            validate_v72_record(row, expected[key], binding)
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
                validate_v72_record(row, expected[key], binding)
                line = json.dumps(row, allow_nan=False)
            except Exception as exc:
                failure = dict(item_key=key, error=str(exc), traceback=traceback.format_exc(),
                               v72_source_sha256=V72_SOURCE_SHA256,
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
