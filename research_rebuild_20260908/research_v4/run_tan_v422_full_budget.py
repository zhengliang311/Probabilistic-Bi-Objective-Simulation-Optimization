"""Full-search-budget G0/G1 comparison with resumable complete-vector records.

A resumed arm loads and checks its history once. Subsequent decisions consume
the in-memory response prefix. Terminal recommendations are saved before the
next response at each checkpoint; validation and analytic truth scoring are
performed only after all twelve 4096-response searches finish.
"""

import argparse
from datetime import datetime, timezone
import json
from math import isfinite
from pathlib import Path
from time import perf_counter

import numpy as np
import psutil

from .adaptive_b_g0_step import AdaptiveStepSettings, choose_next_action
from .run_tan_search import REFERENCES
from .run_tan_v418_prospective import _read, _save_or_match, _write_new
from .run_tan_v421_comparison import _save_panel, _panel_designs
from .tan_stress_benchmarks import TanStressBenchmark
from .tan_v417_risk_shadow import make_fixed_panel
from .tan_v418_terminal import save_checkpoint_recommendation


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_v422_full_budget_20260930"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026100423, 2026100424)
BLOCKS = tuple((problem, seed) for problem in PROBLEMS for seed in SEEDS)
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
POLICIES = ("G0", "G1")
ARM_CODES = {"shared": 0, "G0": 1, "G1": 2}
GEOMETRY_STREAM = 20261204
RESPONSE_STREAM = 20261201
ACTION_STREAM = 20261202
PANEL_STREAM = 20261203
TERMINAL_STREAM = 20261205
VALIDATION_STREAM = 20261206
ACTION_ARM_SEED_CODE = 9
INITIAL_CALLS = 128
LAST_CALL = 4096
CHECKPOINTS = (128, 512, 1024, 2048, 4096)
SETTINGS = AdaptiveStepSettings()
PROGRESS_EVERY = 32


def block_dir(problem, seed, output_root=OUTPUT_ROOT):
    return Path(output_root) / f"{problem}_{seed}"


def _selected_blocks(problem=None, geometry_seed=None):
    if (problem is None) != (geometry_seed is None):
        raise ValueError("problem and geometry seed must be supplied together")
    if problem is None:
        return BLOCKS
    if (problem, geometry_seed) not in BLOCKS:
        raise ValueError("unknown problem/geometry block")
    return ((problem, geometry_seed),)


def _protocol(problem, seed):
    search_calls = INITIAL_CALLS + 2 * (LAST_CALL - INITIAL_CALLS)
    return {"problem": problem, "geometry_seed": seed, "regime": "heteroscedastic_gaussian",
            "reference": list(REFERENCES[problem]), "initial_designs": 16,
            "initial_replications": 8, "shared_calls": INITIAL_CALLS,
            "logical_search_calls_per_arm": LAST_CALL,
            "learning_calls_per_arm": LAST_CALL - INITIAL_CALLS,
            "logical_total_calls_upper_per_arm": LAST_CALL + 8 * 512,
            "planned_search_calls": search_calls,
            "planned_total_calls_upper": search_calls + 2 * 8 * 512,
            "arms": list(POLICIES), "arm_codes": ARM_CODES,
            "geometry_stream": GEOMETRY_STREAM, "response_stream": RESPONSE_STREAM,
            "action_stream": ACTION_STREAM, "panel_stream": PANEL_STREAM,
            "terminal_stream": TERMINAL_STREAM, "validation_stream": VALIDATION_STREAM,
            "action_arm_seed_code": ACTION_ARM_SEED_CODE,
            "response_seed_scheme": ["response_stream", "problem_code", "geometry_seed",
                                     "arm_code", "one_based_call", "design_coordinates"],
            "checkpoints": list(CHECKPOINTS), "settings": vars(SETTINGS),
            "learning_rule": "one current-policy KG action followed by one complete response",
            "terminal_rule": "up to eight visited designs; 512 independent validation responses per design",
            "g1_fantasy_noise_field": "fixed_at_prefix_fit"}


def _geometry(problem, seed):
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    rng = np.random.default_rng(np.random.SeedSequence(
        [GEOMETRY_STREAM, PROBLEM_CODES[problem], seed]))
    initial = []
    while len(initial) < 16:
        design = domain.sample(rng)
        if design not in initial:
            initial.append(design)
    panel = make_fixed_panel(domain, initial, problem_code=PROBLEM_CODES[problem],
                             geometry_seed=seed, stream=PANEL_STREAM)
    return {"initial_designs": [list(point) for point in initial],
            "schedule": [list(point) for point in initial for _ in range(8)],
            "panel": [list(point) for point in panel]}


def prepare(output_root=OUTPUT_ROOT, *, problem=None, geometry_seed=None):
    selected = _selected_blocks(problem, geometry_seed)
    for name, seed in selected:
        folder = block_dir(name, seed, output_root)
        _save_or_match(folder / "protocol.json", _protocol(name, seed))
        _save_or_match(folder / "geometry.json", _geometry(name, seed))
    per_block = _protocol(*selected[0])
    return {"blocks": len(selected), "planned_search_calls": per_block["planned_search_calls"] * len(selected),
            "planned_total_calls_upper": per_block["planned_total_calls_upper"] * len(selected),
            "new_physical_calls": 0}


def _context(problem, seed, output_root):
    folder = block_dir(problem, seed, output_root)
    if _read(folder / "protocol.json") != _protocol(problem, seed):
        raise ValueError("saved block protocol differs from full-budget comparison")
    return folder, _read(folder / "geometry.json"), TanStressBenchmark(problem, "heteroscedastic_gaussian")


def response_rng(problem, seed, arm_code, call, design, *, stream=RESPONSE_STREAM):
    return np.random.default_rng(np.random.SeedSequence(
        [stream, PROBLEM_CODES[problem], seed, arm_code, call, *design]))


def _check_attempts(folder, rows, code):
    folder = Path(folder)
    if list(folder.glob("failure_*.json")):
        raise RuntimeError(f"failed physical attempt in {folder}")
    saved = {row["call"]: row for row in rows}
    for path in folder.glob("pending_*.json"):
        pending = _read(path)
        response = saved.get(pending["call"])
        if (response is None or response["design"] != pending["design"]
                or pending["response_stream"] != RESPONSE_STREAM
                or pending["physical_code"] != code):
            raise RuntimeError(f"unresolved physical attempt: {path}")
        path.unlink()


def _physical_response(folder, benchmark, problem, seed, arm, call, design, *, shared=False):
    folder = Path(folder)
    design = list(benchmark.domain.validate_design(design))
    pending, failure = folder / f"pending_{call}.json", folder / f"failure_{call}.json"
    response_path = folder / ("responses.jsonl" if shared else f"response_{call}.json")
    if pending.exists() or failure.exists() or (not shared and response_path.exists()):
        raise RuntimeError(f"physical call {call} has already been attempted or saved")
    code = ARM_CODES[arm]
    simulator = benchmark.make_simulator(response_rng(problem, seed, code, call, design))
    _write_new(pending, {"call": call, "design": design,
                         "response_stream": RESPONSE_STREAM, "physical_code": code})
    try:
        response = simulator(design)
        if len(response) != 3 or not all(isfinite(float(value)) for value in response):
            raise ValueError("simulator returned an invalid complete response")
    except Exception as exc:
        _write_new(failure, {"call": call, "design": design, "error": repr(exc)})
        raise
    row = {"call": call, "design": design, "response": [float(v) for v in response]}
    if shared:
        with response_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")
            handle.flush()
    else:
        _write_new(response_path, {**row, "response_stream": RESPONSE_STREAM, "physical_code": code})
    pending.unlink()
    return row


def _shared_rows(folder, geometry):
    path = folder / "shared/responses.jsonl"
    rows = ([] if not path.exists() else [json.loads(line) for line in
                                        path.read_text(encoding="utf-8").splitlines()])
    if len(rows) > INITIAL_CALLS:
        raise ValueError("shared response log exceeds initialization budget")
    for index, row in enumerate(rows, 1):
        if (set(row) != {"call", "design", "response"} or row["call"] != index
                or row["design"] != geometry["schedule"][index - 1]
                or len(row["response"]) != 3 or not all(isfinite(float(v)) for v in row["response"])):
            raise ValueError("shared response differs from fixed initialization schedule")
    return rows


def _memory_record():
    info = psutil.Process().memory_info()
    return {"working_set_bytes": int(info.rss), "peak_working_set_bytes": int(info.peak_wset),
            "memory_scope": "current process; peak since process start"}


def _timed_record(started, **values):
    return {**values, "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": perf_counter() - started, **_memory_record()}


def _append_record(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value) + "\n")


def initialize(output_root=OUTPUT_ROOT, stop=INITIAL_CALLS, *, problem=None, geometry_seed=None):
    if type(stop) is not int or not 0 <= stop <= INITIAL_CALLS:
        raise ValueError("initial stop must lie in 0..128")
    prepare(output_root, problem=problem, geometry_seed=geometry_seed)
    counts = {}
    for name, seed in _selected_blocks(problem, geometry_seed):
        started = perf_counter()
        folder, geometry, benchmark = _context(name, seed, output_root)
        rows = _shared_rows(folder, geometry)
        _check_attempts(folder / "shared", rows, ARM_CODES["shared"])
        before = len(rows)
        if stop < before:
            raise ValueError("requested stop precedes saved initialization")
        try:
            for index in range(before, stop):
                rows.append(_physical_response(folder / "shared", benchmark, name, seed,
                                               "shared", index + 1, geometry["schedule"][index], shared=True))
        finally:
            _append_record(folder / "shared/runtime_segments.jsonl", _timed_record(
                started, phase="initialization", responses_before=before, responses_after=len(rows)))
        counts[f"{name}_{seed}"] = len(rows)
    return {"initial_completed_by_block": counts, "physical_calls_in_selected_blocks": sum(counts.values())}


def _query_record(count, decision, policy, visited):
    return {"phase": "query", "arm": policy, "training_responses": count,
            "selected_design": decision["selected_design"],
            "points": [{"design": decision["selected_design"],
                        "visited": tuple(decision["selected_design"]) in visited,
                        policy: {"p_hat": decision["selected_predictive_violation_probability"],
                                 "Q": decision["selected_model_conditional_safety_probability"]}}]}


def _check_decision(decision, domain, problem, seed, policy, count, visited):
    design = list(domain.validate_design(decision["selected_design"]))
    if (decision["policy"] != policy or decision["arm"] != policy
            or decision["calls_before"] != count or decision["selected_design"] != design
            or decision["selected_type"] != ("repeat" if tuple(design) in visited else "new")
            or decision["arm_seed"] != seed * 10 + ACTION_ARM_SEED_CODE
            or decision["response_stream"] != RESPONSE_STREAM or decision["action_stream"] != ACTION_STREAM
            or decision["geometry_seed"] != seed or decision["physical_code"] != ARM_CODES[policy]
            or decision["settings"] != vars(SETTINGS)):
        raise ValueError("saved action differs from the current response prefix")
    return design


def _load_arm_history(folder, shared, domain, problem, seed, policy):
    """One chronological disk read per resumed arm, with no simulation."""
    rows = list(shared)
    if len(rows) != INITIAL_CALLS:
        raise ValueError("128 shared complete responses required before search")
    visited = {tuple(row["design"]) for row in rows}
    paths = sorted((folder / policy).glob("response_*.json"), key=lambda p: int(p.stem.split("_")[-1]))
    for path in paths:
        call = len(rows) + 1
        if int(path.stem.split("_")[-1]) != call or call > LAST_CALL:
            raise ValueError("saved arm chronology has a gap or exceeds search budget")
        decision = _read(folder / policy / f"decision_{call}.json")
        design = _check_decision(decision, domain, problem, seed, policy, len(rows), visited)
        query, response = _read(folder / policy / f"shadow_{call}.json"), _read(path)
        if (query != _query_record(len(rows), decision, policy, visited)
                or response["call"] != call or response["design"] != design
                or response["response_stream"] != RESPONSE_STREAM or response["physical_code"] != ARM_CODES[policy]
                or len(response["response"]) != 3 or not all(isfinite(float(v)) for v in response["response"])):
            raise ValueError("saved response differs from its pre-response action and prediction")
        rows.append({key: response[key] for key in ("call", "design", "response")})
        visited.add(tuple(design))
    _check_attempts(folder / policy, rows[INITIAL_CALLS:], ARM_CODES[policy])
    return rows, visited


def _save_decision(folder, domain, problem, seed, policy, rows, visited):
    call = len(rows) + 1
    path = folder / policy / f"decision_{call}.json"
    if path.exists():
        decision = _read(path)
    else:
        decision = choose_next_action(rows, domain, REFERENCES[problem], policy, stream=ACTION_STREAM,
                                      problem_code=PROBLEM_CODES[problem], arm_seed=seed * 10 + ACTION_ARM_SEED_CODE,
                                      settings=SETTINGS)
        decision.update(arm=policy, response_stream=RESPONSE_STREAM, action_stream=ACTION_STREAM,
                        geometry_seed=seed, physical_code=ARM_CODES[policy])
        _write_new(path, decision)
    _check_decision(decision, domain, problem, seed, policy, len(rows), visited)
    return decision


def _check_checkpoint(folder, geometry, domain, problem, seed, policy, rows):
    checkpoint = len(rows)
    recommendation = _read(folder / policy / f"recommendation_{checkpoint}.json")
    visited = list(dict.fromkeys(tuple(row["design"]) for row in rows))
    indices = recommendation["recommended_indices"]
    if (recommendation["response_prefix"] != rows or recommendation["checkpoint"] != checkpoint
            or recommendation["training_responses"] != checkpoint
            or recommendation.get("risk_policy", "G0") != policy
            or recommendation["terminal_stream"] != TERMINAL_STREAM
            or recommendation["problem_code"] != PROBLEM_CODES[problem]
            or recommendation["geometry_seed"] != seed or recommendation["reference"] != list(REFERENCES[problem])
            or recommendation["nominal_validation_replications"] != 512 or recommendation["max_selected"] != 8
            or recommendation["validation_cutoff_used_in_working_rule"] != 13
            or recommendation["visited_designs"] != [list(p) for p in visited]
            or len(indices) > 8 or len(set(indices)) != len(indices)
            or any(type(i) is not int or not 0 <= i < len(visited) for i in indices)
            or recommendation["recommended_designs"] != [list(visited[i]) for i in indices]):
        raise ValueError("checkpoint recommendation differs from its exact search prefix")
    shadow = _read(folder / policy / f"shadow_terminal_{checkpoint}.json")
    if (shadow["phase"] != "checkpoint" or shadow["arm"] != policy or shadow["training_responses"] != checkpoint
            or shadow["selected_design"] is not None
            or [point["design"] for point in shadow["points"]] != [list(p) for p in _panel_designs(geometry, domain)]):
        raise ValueError("checkpoint risk predictions differ from the fixed panel")


def _save_checkpoint(folder, geometry, domain, problem, seed, policy, rows, started):
    checkpoint = len(rows)
    if checkpoint not in CHECKPOINTS:
        raise ValueError("unknown full-search checkpoint")
    _save_panel(folder / policy / f"shadow_terminal_{checkpoint}.json", rows, domain, geometry, policy)
    save_checkpoint_recommendation(folder / policy / f"recommendation_{checkpoint}.json", rows, domain,
                                   REFERENCES[problem], problem_code=PROBLEM_CODES[problem], geometry_seed=seed,
                                   checkpoint=checkpoint, stream=TERMINAL_STREAM, risk_policy=policy)
    _check_checkpoint(folder, geometry, domain, problem, seed, policy, rows)
    path = folder / policy / f"runtime_checkpoint_{checkpoint}.json"
    if not path.exists():
        _write_new(path, _timed_record(started, phase="checkpoint", logical_search_responses=checkpoint))


def preflight_completed_search(output_root=OUTPUT_ROOT):
    for problem, seed in BLOCKS:
        folder, geometry, benchmark = _context(problem, seed, output_root)
        shared = _shared_rows(folder, geometry)
        _check_attempts(folder / "shared", shared, ARM_CODES["shared"])
        for policy in POLICIES:
            rows, _ = _load_arm_history(folder, shared, benchmark.domain, problem, seed, policy)
            if len(rows) != LAST_CALL:
                raise ValueError("all full-budget search arms must finish before validation")
            for checkpoint in CHECKPOINTS:
                _check_checkpoint(folder, geometry, benchmark.domain, problem, seed, policy, rows[:checkpoint])
    return {"blocks": len(BLOCKS), "arms_per_block": 2, "shared_calls": INITIAL_CALLS * len(BLOCKS),
            "learning_calls": 2 * (LAST_CALL - INITIAL_CALLS) * len(BLOCKS),
            "actual_search_calls": (INITIAL_CALLS + 2 * (LAST_CALL - INITIAL_CALLS)) * len(BLOCKS),
            "terminal_validation_calls": 0, "unresolved_attempts": 0, "response_stream": RESPONSE_STREAM}


def _maybe_global_completion(output_root):
    if not all((block_dir(problem, seed, output_root) / policy / f"recommendation_{LAST_CALL}.json").exists()
               for problem, seed in BLOCKS for policy in POLICIES):
        return False
    complete = preflight_completed_search(output_root)
    try:
        _save_or_match(Path(output_root) / "completion.json", complete)
    except FileExistsError:
        if _read(Path(output_root) / "completion.json") != complete:
            raise
    return True


def run(output_root=OUTPUT_ROOT, stop=LAST_CALL, *, problem=None, geometry_seed=None, policy=None):
    if type(stop) is not int or not INITIAL_CALLS <= stop <= LAST_CALL:
        raise ValueError("search stop must lie in 128..4096")
    if policy is not None and policy not in POLICIES:
        raise ValueError("policy must be G0 or G1")
    counts = {}
    for name, seed in _selected_blocks(problem, geometry_seed):
        folder, geometry, benchmark = _context(name, seed, output_root)
        shared = _shared_rows(folder, geometry)
        _check_attempts(folder / "shared", shared, ARM_CODES["shared"])
        for arm in POLICIES if policy is None else (policy,):
            started = perf_counter()
            rows, visited = _load_arm_history(folder, shared, benchmark.domain, name, seed, arm)
            before = len(rows)
            if stop < before:
                raise ValueError("requested stop precedes completed search")
            for checkpoint in CHECKPOINTS:
                if checkpoint < before:
                    _check_checkpoint(folder, geometry, benchmark.domain, name, seed, arm, rows[:checkpoint])
            try:
                if before in CHECKPOINTS:
                    _save_checkpoint(folder, geometry, benchmark.domain, name, seed, arm, rows, started)
                while len(rows) < stop:
                    call = len(rows) + 1
                    decision = _save_decision(folder, benchmark.domain, name, seed, arm, rows, visited)
                    _save_or_match(folder / arm / f"shadow_{call}.json", _query_record(len(rows), decision, arm, visited))
                    rows.append(_physical_response(folder / arm, benchmark, name, seed, arm, call,
                                                   decision["selected_design"]))
                    visited.add(tuple(rows[-1]["design"]))
                    if len(rows) in CHECKPOINTS:
                        _save_checkpoint(folder, geometry, benchmark.domain, name, seed, arm, rows, started)
                    if (len(rows) - INITIAL_CALLS) % PROGRESS_EVERY == 0 or len(rows) == stop:
                        record = _timed_record(started, problem=name, geometry_seed=seed, policy=arm,
                                               logical_search_responses=len(rows), new_complete_responses=len(rows) - before,
                                               model_converged=all(model["converged"] for model in
                                                   (*decision["model_diagnostics"]["objectives"], decision["model_diagnostics"]["risk"])))
                        _append_record(folder / arm / "progress.jsonl", record)
                        print(json.dumps(record), flush=True)
            finally:
                _append_record(folder / arm / "runtime_segments.jsonl", _timed_record(
                    started, phase="search", responses_before=before, responses_after=len(rows)))
            counts[f"{name}_{seed}/{arm}"] = len(rows) - INITIAL_CALLS
    result = {"completed_learning_by_arm": counts, "new_terminal_validation_calls": 0}
    if stop == LAST_CALL:
        result["global_complete"] = _maybe_global_completion(output_root)
    return result


def _jsonl(path):
    return [] if not path.exists() else [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def status(output_root=OUTPUT_ROOT, *, problem=None, geometry_seed=None, policy=None):
    """Read call counts and recorded computational resources without model fitting."""
    blocks = []
    for name, seed in _selected_blocks(problem, geometry_seed):
        folder = block_dir(name, seed, output_root)
        shared = _jsonl(folder / "shared/responses.jsonl")
        branches = [("shared", folder / "shared", {row["call"] for row in shared})]
        for arm in POLICIES if policy is None else (policy,):
            calls = {int(path.stem.split("_")[-1]) for path in (folder / arm).glob("response_*.json")}
            branches.append((arm, folder / arm, calls))
        records = []
        for arm, branch, calls in branches:
            pending = [_read(path) for path in branch.glob("pending_*.json")]
            unresolved = {entry["call"] for entry in pending if entry["call"] not in calls}
            failed = {int(path.stem.split("_")[-1]) for path in branch.glob("failure_*.json")}
            progress = _jsonl(branch / "progress.jsonl")
            runtime = _jsonl(branch / "runtime_segments.jsonl")
            decision_paths = sorted(branch.glob("decision_*.json"), key=lambda p: int(p.stem.split("_")[-1]))
            last = _read(decision_paths[-1]) if decision_paths else None
            diagnostics = None if last is None else last["model_diagnostics"]
            resource = progress[-1] if progress else (runtime[-1] if runtime else None)
            records.append({"arm": arm, "completed_physical_calls": len(calls),
                            "attempted_physical_calls": len(calls) + len(unresolved | (failed - calls)),
                            "failed_or_unresolved_calls": len(unresolved | (failed - calls)),
                            "logical_search_responses": len(calls) + len(shared) if arm != "shared" else len(calls),
                            "last_model_converged": None if diagnostics is None else all(model["converged"] for model in
                                (*diagnostics["objectives"], diagnostics["risk"])),
                            "last_model_training_responses": None if last is None else last["calls_before"],
                            "recorded_runtime_seconds": sum(record["elapsed_seconds"] for record in runtime),
                            "latest_recorded_resources": resource})
        blocks.append({"problem": name, "geometry_seed": seed, "arms": records,
                       "completed_physical_calls": sum(record["completed_physical_calls"] for record in records),
                       "attempted_physical_calls": sum(record["attempted_physical_calls"] for record in records)})
    return {"blocks": blocks, "completed_physical_calls": sum(block["completed_physical_calls"] for block in blocks),
            "attempted_physical_calls": sum(block["attempted_physical_calls"] for block in blocks),
            "actual_terminal_validation_calls": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "initialize", "run", "status"))
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--problem", choices=PROBLEMS)
    parser.add_argument("--geometry-seed", type=int)
    parser.add_argument("--policy", choices=POLICIES)
    parser.add_argument("--stop", type=int)
    args = parser.parse_args()
    selected = {"problem": args.problem, "geometry_seed": args.geometry_seed}
    if args.command == "prepare":
        result = prepare(args.output_root, **selected)
    elif args.command == "initialize":
        result = initialize(args.output_root, INITIAL_CALLS if args.stop is None else args.stop, **selected)
    elif args.command == "run":
        result = run(args.output_root, LAST_CALL if args.stop is None else args.stop, policy=args.policy, **selected)
    else:
        result = status(args.output_root, policy=args.policy, **selected)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
