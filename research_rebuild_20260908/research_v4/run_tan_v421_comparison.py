"""Fresh-response G0/G1 Tan comparison with shared initialization.

Each arm uses its own subsequent complete-vector innovations and role-coded
integration draws. Checkpoint recommendations and risk predictions use only
that arm's response prefix. Actual terminal validation is performed separately.
"""

import argparse
import json
from math import isfinite
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from .adaptive_b_g0_step import AdaptiveStepSettings, choose_next_action
from .continuous_constraint_risk import fit_constraint_risk
from .run_tan_search import REFERENCES
from .run_tan_v418_prospective import _read, _save_or_match, _write_new
from .tan_stress_benchmarks import TanStressBenchmark
from .tan_v417_risk_shadow import make_fixed_panel
from .tan_v418_terminal import save_checkpoint_recommendation


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_v421_comparison_20260930"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026100421, 2026100422)
BLOCKS = tuple((problem, seed) for problem in PROBLEMS for seed in SEEDS)
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
POLICIES = ("G0", "G1")
ARM_CODES = {"shared": 0, "G0": 1, "G1": 2}
GEOMETRY_STREAM = 20261124
RESPONSE_STREAM = 20261121
ACTION_STREAM = 20261122
PANEL_STREAM = 20261123
TERMINAL_STREAM = 20261125
VALIDATION_STREAM = 20261126
ACTION_ARM_SEED_CODE = 9
INITIAL_CALLS = 128
LAST_CALL = 192
CHECKPOINTS = (128, 160, 192)
SETTINGS = AdaptiveStepSettings()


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
    return {"problem": problem, "geometry_seed": seed,
            "regime": "heteroscedastic_gaussian", "reference": list(REFERENCES[problem]),
            "initial_designs": 16, "initial_replications": 8,
            "shared_calls": INITIAL_CALLS, "learning_calls_per_arm": 64,
            "planned_search_calls": 256, "planned_total_calls_upper": 8448,
            "arms": list(POLICIES), "arm_codes": ARM_CODES,
            "response_stream": RESPONSE_STREAM, "action_stream": ACTION_STREAM,
            "geometry_stream": GEOMETRY_STREAM, "panel_stream": PANEL_STREAM,
            "terminal_stream": TERMINAL_STREAM, "validation_stream": VALIDATION_STREAM,
            "action_arm_seed_code": ACTION_ARM_SEED_CODE,
            "response_seed_scheme": ["response_stream", "problem_code", "geometry_seed",
                                     "arm_code", "one_based_call", "design_coordinates"],
            "learning_rule": "one current-policy KG action followed by one complete response",
            "checkpoints": list(CHECKPOINTS), "settings": vars(SETTINGS),
            "terminal_rule": "up to eight visited designs; 512 independent validation replications per design",
            "g1_fantasy_noise_field": "fixed_at_prefix_fit"}


def _geometry(problem, seed):
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    rng = np.random.default_rng(np.random.SeedSequence(
        [GEOMETRY_STREAM, PROBLEM_CODES[problem], seed]))
    designs = []
    while len(designs) < 16:
        design = domain.sample(rng)
        if design not in designs:
            designs.append(design)
    panel = make_fixed_panel(domain, designs, problem_code=PROBLEM_CODES[problem],
                             geometry_seed=seed, stream=PANEL_STREAM)
    return {"initial_designs": [list(point) for point in designs],
            "schedule": [list(point) for point in designs for _ in range(8)],
            "panel": [list(point) for point in panel]}


def prepare(output_root=OUTPUT_ROOT, *, problem=None, geometry_seed=None):
    selected = _selected_blocks(problem, geometry_seed)
    for name, seed in selected:
        folder = block_dir(name, seed, output_root)
        _save_or_match(folder / "protocol.json", _protocol(name, seed))
        _save_or_match(folder / "geometry.json", _geometry(name, seed))
    return {"blocks": len(selected), "planned_search_calls": 256*len(selected),
            "planned_total_calls_upper": 8448*len(selected), "new_physical_calls": 0}


def _context(problem, seed, output_root):
    folder = block_dir(problem, seed, output_root)
    if _read(folder / "protocol.json") != _protocol(problem, seed):
        raise ValueError("saved block protocol differs from v4.21")
    return folder, _read(folder / "geometry.json"), TanStressBenchmark(
        problem, "heteroscedastic_gaussian")


def response_rng(problem, seed, arm_code, call, design, *, stream=RESPONSE_STREAM):
    """Use independent full-vector innovations for each physical call identity."""
    if problem not in PROBLEM_CODES or arm_code not in ARM_CODES.values() or call < 1:
        raise ValueError("invalid physical response identity")
    return np.random.default_rng(np.random.SeedSequence(
        [stream, PROBLEM_CODES[problem], seed, arm_code, call, *design]))


def _check_attempts(folder, rows, code):
    """Recover a saved success, but never repeat a failed or unresolved attempt."""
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
    pending = folder / f"pending_{call}.json"
    failure = folder / f"failure_{call}.json"
    response_path = folder / ("responses.jsonl" if shared else f"response_{call}.json")
    if pending.exists() or failure.exists() or (not shared and response_path.exists()):
        raise RuntimeError(f"physical call {call} has already been attempted or saved")
    code = ARM_CODES[arm]
    _write_new(pending, {"call": call, "design": design,
                         "response_stream": RESPONSE_STREAM, "physical_code": code})
    try:
        response = benchmark.make_simulator(
            response_rng(problem, seed, code, call, design))(design)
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
        _write_new(response_path, {**row, "response_stream": RESPONSE_STREAM,
                                   "physical_code": code})
    pending.unlink()
    return row


def _shared_rows(folder, geometry):
    path = folder / "shared/responses.jsonl"
    rows = ([] if not path.exists() else
            [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()])
    if len(rows) > INITIAL_CALLS:
        raise ValueError("shared response log exceeds 128 calls")
    for index, row in enumerate(rows):
        if (set(row) != {"call", "design", "response"} or row["call"] != index+1
                or row["design"] != geometry["schedule"][index]
                or len(row["response"]) != 3
                or not all(isfinite(float(value)) for value in row["response"])):
            raise ValueError(f"shared response {index+1} differs from schedule")
    return rows


def initialize(output_root=OUTPUT_ROOT, stop=INITIAL_CALLS, *, problem=None, geometry_seed=None):
    if type(stop) is not int or not 0 <= stop <= INITIAL_CALLS:
        raise ValueError("initial stop must lie in 0..128")
    prepare(output_root, problem=problem, geometry_seed=geometry_seed)
    counts = {}
    for name, seed in _selected_blocks(problem, geometry_seed):
        folder, geometry, benchmark = _context(name, seed, output_root)
        rows = _shared_rows(folder, geometry)
        _check_attempts(folder / "shared", rows, ARM_CODES["shared"])
        if stop < len(rows):
            raise ValueError("requested stop precedes saved initialization")
        for index in range(len(rows), stop):
            rows.append(_physical_response(folder / "shared", benchmark, name, seed,
                                           "shared", index+1, geometry["schedule"][index],
                                           shared=True))
        counts[f"{name}_{seed}"] = len(rows)
    return {"initial_completed_by_block": counts,
            "physical_calls_in_selected_blocks": sum(counts.values())}


def _query_record(rows, decision, policy):
    return {"phase": "query", "arm": policy, "training_responses": len(rows),
            "selected_design": decision["selected_design"],
            "points": [{"design": decision["selected_design"],
                        "visited": tuple(decision["selected_design"]) in {
                            tuple(row["design"]) for row in rows},
                        policy: {"p_hat": decision["selected_predictive_violation_probability"],
                                 "Q": decision["selected_model_conditional_safety_probability"]}}]}


def _arm_history(folder, geometry, domain, policy, next_call):
    rows = _shared_rows(folder, geometry)
    if len(rows) != INITIAL_CALLS:
        raise ValueError("128 shared complete responses required")
    visited = {tuple(row["design"]) for row in rows}
    for call in range(129, next_call):
        decision = _read(folder / policy / f"decision_{call}.json")
        query = _read(folder / policy / f"shadow_{call}.json")
        response = _read(folder / policy / f"response_{call}.json")
        design = list(domain.validate_design(decision["selected_design"]))
        if (decision["policy"] != policy or decision["arm"] != policy
                or decision["calls_before"] != call-1
                or decision["response_stream"] != RESPONSE_STREAM
                or decision["action_stream"] != ACTION_STREAM
                or decision["physical_code"] != ARM_CODES[policy]
                or decision["selected_type"] != ("repeat" if tuple(design) in visited else "new")
                or query != _query_record(rows, decision, policy)
                or response["call"] != call or response["design"] != design
                or response["response_stream"] != RESPONSE_STREAM
                or response["physical_code"] != ARM_CODES[policy]
                or len(response["response"]) != 3
                or not all(isfinite(float(v)) for v in response["response"])):
            raise ValueError(f"{policy} saved call {call} differs from pre-response decision")
        rows.append({key: response[key] for key in ("call", "design", "response")})
        visited.add(tuple(design))
    return rows


def _next_arm_call(folder, geometry, domain, policy):
    completed = 0
    for call in range(129, LAST_CALL+1):
        if (folder / policy / f"response_{call}.json").exists():
            if call != 129+completed:
                raise ValueError(f"{policy} response chronology has a gap")
            completed += 1
    rows = _arm_history(folder, geometry, domain, policy, 129+completed)
    _check_attempts(folder / policy, rows[128:], ARM_CODES[policy])
    return 129+completed


def _save_decision(folder, domain, problem, seed, policy, rows):
    call = len(rows)+1
    path = folder / policy / f"decision_{call}.json"
    if path.exists():
        decision = _read(path)
    else:
        decision = choose_next_action(rows, domain, REFERENCES[problem], policy,
                                      stream=ACTION_STREAM, problem_code=PROBLEM_CODES[problem],
                                      arm_seed=seed*10+ACTION_ARM_SEED_CODE, settings=SETTINGS)
        decision.update(arm=policy, response_stream=RESPONSE_STREAM, action_stream=ACTION_STREAM,
                        geometry_seed=seed, physical_code=ARM_CODES[policy])
        _write_new(path, decision)
    design = list(domain.validate_design(decision["selected_design"]))
    if (decision["policy"] != policy or decision["arm"] != policy
            or decision["calls_before"] != len(rows) or decision["selected_design"] != design
            or decision["selected_type"] != ("repeat" if tuple(design) in {
                tuple(row["design"]) for row in rows} else "new")
            or decision["arm_seed"] != seed*10+ACTION_ARM_SEED_CODE
            or decision["response_stream"] != RESPONSE_STREAM
            or decision["action_stream"] != ACTION_STREAM
            or decision["geometry_seed"] != seed or decision["physical_code"] != ARM_CODES[policy]):
        raise ValueError("saved decision differs from current arm response prefix")
    return decision


def _panel_designs(geometry, domain):
    axis = tuple((value,)+(0,)*(domain.dimension-1) for value in domain.levels[0])
    return axis + tuple(tuple(point) for point in geometry["panel"])


def _save_panel(path, rows, domain, geometry, policy):
    points = _panel_designs(geometry, domain)
    if path.exists():
        saved = _read(path)
        if (saved["phase"] != "checkpoint" or saved["arm"] != policy
                or saved["training_responses"] != len(rows)
                or saved["selected_design"] is not None
                or [row["design"] for row in saved["points"]] != [list(p) for p in points]):
            raise ValueError("saved panel differs from checkpoint identity")
        return saved
    raw_designs = [domain.validate_design(row["design"]) for row in rows]
    model = fit_constraint_risk(
        np.asarray([domain.normalize(point) for point in raw_designs]), raw_designs,
        np.asarray([row["response"][2] for row in rows]),
        residual=False, heteroscedastic=(policy == "G1"))
    if not model.diagnostics["converged"]:
        raise RuntimeError("checkpoint risk model did not converge")
    prediction = model.predict(np.asarray([domain.normalize(point) for point in points]))
    mean = np.asarray(prediction["mean"])
    variance = np.asarray(prediction["latent_variance"])
    sd = np.sqrt(prediction["noise_variance"])
    q = np.where(variance > 0., ndtr((ndtri(.05)*sd-mean)/np.sqrt(np.maximum(variance, 1e-300))),
                 (mean <= ndtri(.05)*sd).astype(float))
    visited = set(raw_designs)
    record = {"phase": "checkpoint", "arm": policy, "training_responses": len(rows),
              "selected_design": None,
              "points": [{"design": list(point), "visited": point in visited,
                          policy: {"p_hat": float(prediction["probability"][index]),
                                   "Q": float(q[index]), "noise_sd": float(sd[index]),
                                   "mean_q95": float(mean[index]+ndtri(.95)*sd[index])}}
                         for index, point in enumerate(points)],
              "model_diagnostics": dict(model.diagnostics)}
    _write_new(path, record)
    return record


def _save_checkpoint(folder, geometry, domain, problem, seed, policy, rows):
    checkpoint = len(rows)
    if checkpoint not in CHECKPOINTS:
        raise ValueError("unknown response checkpoint")
    _save_panel(folder / policy / f"shadow_terminal_{checkpoint}.json",
                rows, domain, geometry, policy)
    return save_checkpoint_recommendation(
        folder / policy / f"recommendation_{checkpoint}.json", rows, domain, REFERENCES[problem],
        problem_code=PROBLEM_CODES[problem], geometry_seed=seed, checkpoint=checkpoint,
        stream=TERMINAL_STREAM, risk_policy=policy)


def preflight_completed_search(output_root=OUTPUT_ROOT):
    """Verify all frozen search prefixes before any terminal validation or truth scoring."""
    for problem, seed in BLOCKS:
        folder, geometry, benchmark = _context(problem, seed, output_root)
        shared = _shared_rows(folder, geometry)
        _check_attempts(folder / "shared", shared, ARM_CODES["shared"])
        if len(shared) != 128:
            raise ValueError("full shared initialization missing")
        for policy in POLICIES:
            if _next_arm_call(folder, geometry, benchmark.domain, policy) != LAST_CALL+1:
                raise ValueError("all 192-response search arms must finish before validation")
            rows = _arm_history(folder, geometry, benchmark.domain, policy, LAST_CALL+1)
            for checkpoint in CHECKPOINTS:
                recommendation = _read(folder / policy / f"recommendation_{checkpoint}.json")
                prefix = rows[:checkpoint]
                visited = list(dict.fromkeys(tuple(row["design"]) for row in prefix))
                indices = recommendation["recommended_indices"]
                if (recommendation["response_prefix"] != prefix
                        or recommendation["checkpoint"] != checkpoint
                        or recommendation["training_responses"] != checkpoint):
                    raise ValueError("terminal recommendation differs from search prefix")
                if (recommendation.get("risk_policy", "G0") != policy
                        or recommendation["terminal_stream"] != TERMINAL_STREAM
                        or recommendation["problem_code"] != PROBLEM_CODES[problem]
                        or recommendation["geometry_seed"] != seed
                        or recommendation["reference"] != list(REFERENCES[problem])
                        or recommendation["nominal_validation_replications"] != 512
                        or recommendation["max_selected"] != 8
                        or recommendation["validation_cutoff_used_in_working_rule"] != 13
                        or recommendation["visited_designs"] != [list(p) for p in visited]
                        or len(indices) > 8 or len(set(indices)) != len(indices)
                        or any(type(i) is not int or not 0 <= i < len(visited) for i in indices)
                        or recommendation["recommended_designs"] != [list(visited[i]) for i in indices]):
                    raise ValueError("terminal recommendation policy or visited-set indices differ")
                shadow = _read(folder / policy / f"shadow_terminal_{checkpoint}.json")
                if (shadow["phase"] != "checkpoint" or shadow["arm"] != policy
                        or shadow["training_responses"] != checkpoint
                        or shadow["selected_design"] is not None
                        or [point["design"] for point in shadow["points"]] != [
                            list(p) for p in _panel_designs(geometry, benchmark.domain)]):
                    raise ValueError("checkpoint panel differs from fixed design panel")
    return {"blocks": len(BLOCKS), "arms_per_block": 2, "shared_calls": 128*len(BLOCKS),
            "learning_calls": 128*len(BLOCKS), "actual_search_calls": 256*len(BLOCKS),
            "terminal_validation_calls": 0, "unresolved_attempts": 0,
            "response_stream": RESPONSE_STREAM}


def _maybe_global_completion(output_root):
    for problem, seed in BLOCKS:
        folder = block_dir(problem, seed, output_root)
        for policy in POLICIES:
            if not (folder / policy / "recommendation_192.json").exists():
                return False
    completion = preflight_completed_search(output_root)
    try:
        _save_or_match(Path(output_root) / "completion.json", completion)
    except FileExistsError:
        if _read(Path(output_root) / "completion.json") != completion:
            raise
    return True


def run(output_root=OUTPUT_ROOT, stop=LAST_CALL, *, problem=None, geometry_seed=None, policy=None):
    if type(stop) is not int or not 129 <= stop <= LAST_CALL:
        raise ValueError("search stop must lie in 129..192")
    if policy is not None and policy not in POLICIES:
        raise ValueError("policy must be G0 or G1")
    counts = {}
    for name, seed in _selected_blocks(problem, geometry_seed):
        folder, geometry, benchmark = _context(name, seed, output_root)
        shared = _shared_rows(folder, geometry)
        _check_attempts(folder / "shared", shared, ARM_CODES["shared"])
        if len(shared) != 128:
            raise ValueError("128 shared complete responses required before search")
        for arm in POLICIES if policy is None else (policy,):
            next_call = _next_arm_call(folder, geometry, benchmark.domain, arm)
            if stop < next_call-1:
                raise ValueError("requested stop precedes completed search")
            for checkpoint in (128, 160):
                if next_call > checkpoint+1 and any(not (folder / arm / filename).exists() for filename in (
                        f"recommendation_{checkpoint}.json", f"shadow_terminal_{checkpoint}.json")):
                    raise ValueError(f"{checkpoint} checkpoint missing before later responses")
            _save_checkpoint(folder, geometry, benchmark.domain, name, seed, arm, shared)
            while next_call <= stop:
                rows = _arm_history(folder, geometry, benchmark.domain, arm, next_call)
                if next_call == 161:
                    _save_checkpoint(folder, geometry, benchmark.domain, name, seed, arm, rows)
                decision = _save_decision(folder, benchmark.domain, name, seed, arm, rows)
                _save_or_match(folder / arm / f"shadow_{next_call}.json", _query_record(rows, decision, arm))
                _physical_response(folder / arm, benchmark, name, seed, arm,
                                   next_call, decision["selected_design"])
                next_call += 1
            if next_call in (161, 193):
                _save_checkpoint(folder, geometry, benchmark.domain, name, seed, arm,
                                 _arm_history(folder, geometry, benchmark.domain, arm, next_call))
            counts[f"{name}_{seed}/{arm}"] = next_call-129
    result = {"completed_learning_by_arm": counts, "new_terminal_validation_calls": 0}
    if stop == LAST_CALL:
        result["global_complete"] = _maybe_global_completion(output_root)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "initialize", "run"))
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--problem", choices=PROBLEMS)
    parser.add_argument("--geometry-seed", type=int)
    parser.add_argument("--policy", choices=POLICIES)
    parser.add_argument("--stop", type=int)
    args = parser.parse_args()
    selection = {"problem": args.problem, "geometry_seed": args.geometry_seed}
    if args.command == "prepare":
        result = prepare(args.output_root, **selection)
    elif args.command == "initialize":
        result = initialize(args.output_root, INITIAL_CALLS if args.stop is None else args.stop, **selection)
    else:
        result = run(args.output_root, LAST_CALL if args.stop is None else args.stop,
                     policy=args.policy, **selection)
    print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
