"""Fresh-response Tan comparison of sequential and fixed-eight G0 KG.

Preparation fixes geometry without simulation. Each simulator attempt is
reserved after its design and shadow prediction are saved. An unresolved
attempt is never silently repeated. Both arms score the same coordinate-
augmented new/repeat action pool; fixed-eight scores one response's value
before committing eight independent replications to the selected design.
"""

import argparse
import json
from math import isfinite
from pathlib import Path

import numpy as np

from .adaptive_b_g0_step import AdaptiveStepSettings, choose_next_action
from .fixed_search import _json
from .run_tan_search import REFERENCES
from .tan_stress_benchmarks import TanStressBenchmark
from .tan_v417_risk_shadow import (fit_shadow_state, make_fixed_panel,
                                   predict_shadow)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_v417_prospective_20261101"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026100417, 2026100418)
BLOCKS = tuple((problem, seed) for problem in PROBLEMS for seed in SEEDS)
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
ARMS = ("sequential", "fixed8")
ARM_CODES = {"shared": 0, "sequential": 1, "fixed8": 2}
GEOMETRY_STREAM = 20261104
RESPONSE_STREAM = 20261101
ACTION_STREAM = 20261102
PANEL_STREAM = 20261103
ACTION_ARM_SEED_CODE = 9
INITIAL_CALLS = 128
LAST_CALL = 160
SETTINGS = AdaptiveStepSettings()


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, default=_json)
        handle.write("\n")


def _save_or_match(path, value):
    path = Path(path)
    if path.exists():
        if _read(path) != value:
            raise ValueError(f"saved record differs from fixed experiment: {path}")
    else:
        _write_new(path, value)


def _selected_blocks(problem=None, geometry_seed=None):
    if (problem is None) != (geometry_seed is None):
        raise ValueError("problem and geometry seed must be supplied together")
    if problem is None:
        return BLOCKS
    pair = (problem, geometry_seed)
    if pair not in BLOCKS:
        raise ValueError("unknown problem/geometry block")
    return (pair,)


def block_dir(problem, seed, output_root=OUTPUT_ROOT):
    return Path(output_root) / f"{problem}_{seed}"


def _geometry(problem, seed):
    benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
    domain = benchmark.domain
    rng = np.random.default_rng(np.random.SeedSequence(
        [GEOMETRY_STREAM, PROBLEM_CODES[problem], seed]))
    designs = []
    seen = set()
    while len(designs) < 16:
        point = domain.sample(rng)
        if point not in seen:
            seen.add(point)
            designs.append(point)
    schedule = [list(point) for point in designs for _ in range(8)]
    panel = make_fixed_panel(domain, designs,
                             problem_code=PROBLEM_CODES[problem],
                             geometry_seed=seed, stream=PANEL_STREAM)
    if len(panel) != 256 or len(set(panel)) != 256:
        raise ValueError("fixed panel must contain 256 distinct sampled designs")
    return {"initial_designs": [list(point) for point in designs],
            "schedule": schedule, "panel": [list(point) for point in panel]}


def prepare(output_root=OUTPUT_ROOT, *, problem=None, geometry_seed=None):
    selected = _selected_blocks(problem, geometry_seed)
    for item_problem, seed in selected:
        folder = block_dir(item_problem, seed, output_root)
        protocol = {
            "problem": item_problem, "geometry_seed": seed,
            "regime": "heteroscedastic_gaussian",
            "reference": list(REFERENCES[item_problem]),
            "initial_designs": 16, "initial_replications": 8,
            "shared_calls": INITIAL_CALLS, "learning_calls_per_arm": 32,
            "planned_physical_calls": 192,
            "response_stream": RESPONSE_STREAM, "action_stream": ACTION_STREAM,
            "panel_stream": PANEL_STREAM,
            "geometry_stream": GEOMETRY_STREAM, "arm_codes": ARM_CODES,
            "action_arm_seed_code": ACTION_ARM_SEED_CODE,
            "response_seed_scheme": ["response_stream", "problem_code",
                                     "geometry_seed", "arm_code", "one_based_call"],
            "first_action_computation": "one shared G0 KG decision cloned to both arms before either response",
            "fixed8_selection_rule": "one-response G0 KG score on coordinate-augmented new/repeat pool, then eight independent replications",
            "settings": vars(SETTINGS),
        }
        _save_or_match(folder / "protocol.json", protocol)
        _save_or_match(folder / "geometry.json", _geometry(item_problem, seed))
    return {"blocks": len(selected), "planned_physical_calls": 192*len(selected),
            "new_physical_calls": 0}


def _context(problem, seed, output_root):
    folder = block_dir(problem, seed, output_root)
    protocol = _read(folder / "protocol.json")
    if (protocol["problem"] != problem or protocol["geometry_seed"] != seed
            or protocol["response_stream"] != RESPONSE_STREAM
            or protocol["action_stream"] != ACTION_STREAM
            or protocol["settings"] != vars(SETTINGS)):
        raise ValueError("saved block protocol differs from v4.17")
    return folder, _read(folder / "geometry.json"), TanStressBenchmark(
        problem, "heteroscedastic_gaussian")


def response_rng(problem, seed, arm_code, call, *, stream=RESPONSE_STREAM):
    """One independent full-vector innovation per physical call identity."""
    if (problem not in PROBLEM_CODES or arm_code not in ARM_CODES.values()
            or type(seed) is not int or type(call) is not int or call < 1):
        raise ValueError("invalid physical response identity")
    return np.random.default_rng(np.random.SeedSequence(
        [stream, PROBLEM_CODES[problem], seed, arm_code, call]))


def _physical_response(folder, benchmark, problem, seed, arm, call, design,
                       *, shared=False):
    """Save an attempt before invoking the simulator, including on failure."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    design = list(benchmark.domain.validate_design(design))
    pending = folder / f"pending_{call}.json"
    if pending.exists():
        raise RuntimeError(f"unresolved physical attempt: {pending}")
    response_path = folder / ("responses.jsonl" if shared else f"response_{call}.json")
    if not shared and response_path.exists():
        raise ValueError(f"response already recorded: {response_path}")
    code = ARM_CODES[arm]
    _write_new(pending, {"call": call, "design": design,
                         "response_stream": RESPONSE_STREAM, "physical_code": code})
    try:
        response = benchmark.make_simulator(response_rng(problem, seed, code, call))(design)
        if len(response) != 3 or not all(isfinite(float(value)) for value in response):
            raise ValueError("simulator returned an invalid complete response")
    except Exception as exc:
        _write_new(folder / f"failure_{call}.json",
                   {"call": call, "design": design, "error": repr(exc)})
        raise
    row = {"call": call, "design": design,
           "response": [float(value) for value in response]}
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
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    schedule = geometry["schedule"]
    if len(rows) > INITIAL_CALLS:
        raise ValueError("shared response log exceeds 128 calls")
    for index, row in enumerate(rows):
        if (set(row) != {"call", "design", "response"}
                or row["call"] != index+1 or row["design"] != schedule[index]
                or len(row["response"]) != 3
                or not all(isfinite(float(value)) for value in row["response"])):
            raise ValueError(f"shared response {index+1} differs from schedule")
    return rows


def run_initializations(output_root=OUTPUT_ROOT, stop=INITIAL_CALLS, *,
                        problem=None, geometry_seed=None):
    if type(stop) is not int or not 0 <= stop <= INITIAL_CALLS:
        raise ValueError("initial stop must lie in 0..128")
    selected = _selected_blocks(problem, geometry_seed)
    prepare(output_root, problem=problem, geometry_seed=geometry_seed)
    counts = {}
    for item_problem, seed in selected:
        folder, geometry, benchmark = _context(item_problem, seed, output_root)
        shared = folder / "shared"
        if list(shared.glob("pending_*.json")):
            raise RuntimeError(f"unresolved shared physical attempt in {shared}")
        rows = _shared_rows(folder, geometry)
        if stop < len(rows):
            raise ValueError("requested stop precedes recorded initial responses")
        for index in range(len(rows), stop):
            rows.append(_physical_response(shared, benchmark, item_problem, seed,
                                           "shared", index+1,
                                           geometry["schedule"][index], shared=True))
        counts[f"{item_problem}_{seed}"] = len(rows)
    return {"initial_completed_by_block": counts,
            "physical_calls_in_selected_blocks": sum(counts.values())}


def _batch_start(call):
    return INITIAL_CALLS + 1 + 8*((call-INITIAL_CALLS-1)//8)


def _arm_history(folder, geometry, domain, arm, next_call):
    rows = _shared_rows(folder, geometry)
    if len(rows) != INITIAL_CALLS:
        raise ValueError("shared initialization must have 128 complete responses")
    for call in range(129, next_call):
        decision_call = call if arm == "sequential" else _batch_start(call)
        decision = _read(folder / arm / f"decision_{decision_call}.json")
        response = _read(folder / arm / f"response_{call}.json")
        design = list(domain.validate_design(decision["selected_design"]))
        if (decision["arm"] != arm or decision["calls_before"] != decision_call-1
                or response["call"] != call or response["design"] != design
                or response["response_stream"] != RESPONSE_STREAM
                or response["physical_code"] != ARM_CODES[arm]
                or len(response["response"]) != 3
                or not all(isfinite(float(v)) for v in response["response"])):
            raise ValueError(f"{arm} call {call} differs from saved decision")
        rows.append({key: response[key] for key in ("call", "design", "response")})
    return rows


def _save_decision(folder, domain, arm, problem, seed, call, rows,
                   *, shared_first=None):
    path = folder / arm / f"decision_{call}.json"
    if path.exists():
        decision = _read(path)
    else:
        if shared_first is None:
            decision = choose_next_action(
                rows, domain, REFERENCES[problem], "G0", stream=ACTION_STREAM,
                problem_code=PROBLEM_CODES[problem],
                arm_seed=seed*10+ACTION_ARM_SEED_CODE, settings=SETTINGS)
        else:
            decision = dict(shared_first)
        decision["arm"] = arm
        if arm == "fixed8":
            decision.update(batch_start_call=call, batch_end_call=call+7)
        decision.update(response_stream=RESPONSE_STREAM, action_stream=ACTION_STREAM,
                        geometry_seed=seed, physical_code=ARM_CODES[arm])
        _write_new(path, decision)
    design = list(domain.validate_design(decision["selected_design"]))
    if (decision["arm"] != arm or decision["calls_before"] != call-1
            or decision["selected_design"] != design
            or decision["response_stream"] != RESPONSE_STREAM
            or decision["action_stream"] != ACTION_STREAM
            or decision["arm_seed"] != seed*10+ACTION_ARM_SEED_CODE
            or decision["physical_code"] != ARM_CODES[arm]
            or decision["geometry_seed"] != seed):
        raise ValueError(f"saved {arm} decision differs at call {call}")
    if arm == "fixed8" and (decision["batch_start_call"] != call
                             or decision["batch_end_call"] != call+7):
        raise ValueError("fixed-eight decision must reserve eight calls")
    return decision


def _public_axis(domain):
    return tuple((value,) + (0,)*(domain.dimension-1) for value in domain.levels[0])


def _save_shadow(path, rows, domain, problem, seed, arm, designs,
                 *, phase, selected_design=None, state_cache=None):
    """Write only response-prefix predictions; never read analytic truth here."""
    path = Path(path)
    if path.exists():
        saved = _read(path)
        if (saved["training_responses"] != len(rows)
                or saved["phase"] != phase or saved["arm"] != arm
                or saved["selected_design"] != selected_design):
            raise ValueError("saved shadow record differs from response prefix")
        return saved
    key = (problem, seed, arm)
    previous = None if state_cache is None else state_cache.get(key)
    if previous is None and state_cache is not None and arm != "shared" and len(rows) == 128:
        previous = state_cache.get((problem, seed, "shared"))
    state = fit_shadow_state(rows, domain, problem_code=PROBLEM_CODES[problem],
                             geometry_seed=seed, arm_code=ARM_CODES[arm],
                             previous=previous)
    if state_cache is not None:
        state_cache[key] = state
    visited = {tuple(row["design"]) for row in rows}
    result = predict_shadow(state, designs, domain, visited_designs=visited,
                            phase=phase, arm=arm,
                            selected_design=selected_design)
    result.update(problem=problem, geometry_seed=seed)
    _write_new(path, result)
    return result


def _panel_designs(geometry, domain):
    return _public_axis(domain) + tuple(tuple(point) for point in geometry["panel"])


def _shared_shadow(folder, geometry, domain, problem, seed, rows, state_cache):
    return _save_shadow(folder / "shared/shadow_128.json", rows, domain,
                        problem, seed, "shared", _panel_designs(geometry, domain),
                        phase="checkpoint", state_cache=state_cache)


def _first_decisions_and_shadows(folder, domain, problem, seed, rows, state_cache):
    """Freeze both first actions and risk predictions before either arm responds."""
    sequential = _save_decision(folder, domain, "sequential", problem, seed, 129, rows)
    fixed = _save_decision(folder, domain, "fixed8", problem, seed, 129, rows,
                           shared_first=sequential)
    if (sequential["selected_design"], sequential["selected_type"]) != (
            fixed["selected_design"], fixed["selected_type"]):
        raise ValueError("first selected design/type differs between arms")
    for arm, decision in (("sequential", sequential), ("fixed8", fixed)):
        _save_shadow(folder / arm / "shadow_129.json", rows, domain, problem, seed,
                     arm, (tuple(decision["selected_design"]),), phase="query",
                     selected_design=decision["selected_design"],
                     state_cache=state_cache)
    _save_or_match(folder / "first_action_match.json", {
        "calls_before": 128, "design": sequential["selected_design"],
        "type": sequential["selected_type"], "action_stream": ACTION_STREAM,
        "arm_seed": seed*10+ACTION_ARM_SEED_CODE,
        "both_pre_response_shadows_saved": True})


def _next_arm_call(folder, geometry, domain, arm):
    completed = 0
    for call in range(129, 161):
        if (folder / arm / f"response_{call}.json").exists():
            if call != 129 + completed:
                raise ValueError(f"{arm} response chronology has a gap")
            completed += 1
    _arm_history(folder, geometry, domain, arm, 129+completed)
    if list((folder / arm).glob("pending_*.json")):
        raise RuntimeError(f"{arm} has an unresolved physical attempt")
    return 129 + completed


def _maybe_global_completion(output_root):
    root = Path(output_root)
    for problem, seed in BLOCKS:
        folder = block_dir(problem, seed, root)
        if not (folder / "protocol.json").exists():
            return False
        _, geometry, benchmark = _context(problem, seed, root)
        if len(_shared_rows(folder, geometry)) != 128:
            return False
        if list(folder.glob("*/pending_*.json")):
            return False
        for arm in ARMS:
            if _next_arm_call(folder, geometry, benchmark.domain, arm) != 161:
                return False
            if not (folder / arm / "shadow_terminal_160.json").exists():
                return False
    completion = {"blocks": len(BLOCKS), "shared_calls": 128*len(BLOCKS),
                  "learning_calls_by_arm": {arm: 32*len(BLOCKS) for arm in ARMS},
                  "actual_physical_calls": 192*len(BLOCKS),
                  "unresolved_attempts": 0, "response_stream": RESPONSE_STREAM}
    try:
        _save_or_match(root / "completion.json", completion)
    except FileExistsError:
        if _read(root / "completion.json") != completion:
            raise
    return True


def run_continuations(output_root=OUTPUT_ROOT, stop=LAST_CALL, *,
                      problem=None, geometry_seed=None):
    if type(stop) is not int or not 128 <= stop <= LAST_CALL:
        raise ValueError("learning stop must lie in 128..160")
    selected = _selected_blocks(problem, geometry_seed)
    counts = {}
    shadow_cache = {}
    for item_problem, seed in selected:
        folder, geometry, benchmark = _context(item_problem, seed, output_root)
        rows = _shared_rows(folder, geometry)
        if len(rows) != INITIAL_CALLS:
            raise ValueError("128 shared responses required before learning")
        if list((folder / "shared").glob("pending_*.json")):
            raise RuntimeError("shared initialization has unresolved attempt")
        _shared_shadow(folder, geometry, benchmark.domain, item_problem, seed,
                       rows, shadow_cache)
        if stop >= 129:
            _first_decisions_and_shadows(folder, benchmark.domain, item_problem,
                                         seed, rows, shadow_cache)
        for arm in ARMS:
            next_call = _next_arm_call(folder, geometry, benchmark.domain, arm)
            if stop < next_call-1:
                raise ValueError("requested stop precedes completed learning calls")
            while next_call <= stop:
                decision_call = next_call if arm == "sequential" else _batch_start(next_call)
                if arm == "fixed8" and next_call != decision_call:
                    history = _arm_history(folder, geometry, benchmark.domain, arm,
                                           decision_call)
                else:
                    history = _arm_history(folder, geometry, benchmark.domain, arm,
                                           next_call)
                decision = _save_decision(folder, benchmark.domain,
                                          arm, item_problem, seed, decision_call,
                                          history)
                shadow_path = folder / arm / f"shadow_{decision_call}.json"
                if arm == "sequential" or next_call == decision_call:
                    _save_shadow(shadow_path, history, benchmark.domain, item_problem,
                                 seed, arm, (tuple(decision["selected_design"]),),
                                 phase="query",
                                 selected_design=decision["selected_design"],
                                 state_cache=shadow_cache)
                elif not shadow_path.exists():
                    raise ValueError("fixed-eight batch is missing its pre-batch shadow")
                _physical_response(folder / arm, benchmark, item_problem, seed,
                                   arm, next_call, decision["selected_design"])
                next_call += 1
            completed = next_call-129
            if completed == 32:
                history = _arm_history(folder, geometry, benchmark.domain, arm, 161)
                _save_shadow(folder / arm / "shadow_terminal_160.json", history,
                             benchmark.domain, item_problem, seed, arm,
                             _panel_designs(geometry, benchmark.domain),
                             phase="checkpoint", state_cache=shadow_cache)
            counts[f"{item_problem}_{seed}/{arm}"] = completed
    total = INITIAL_CALLS*len(selected)+sum(counts.values())
    result = {"selected_blocks": [f"{p}_{s}" for p, s in selected],
            "completed_learning_by_arm": counts,
            "physical_calls_in_selected_blocks": total,
            "terminal_validation_calls": 0}
    if stop == LAST_CALL:
        result["global_complete"] = _maybe_global_completion(output_root)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "run-initializations",
                                           "run-continuations"))
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--problem", choices=PROBLEMS)
    parser.add_argument("--geometry-seed", type=int)
    parser.add_argument("--stop", type=int)
    args = parser.parse_args()
    selection = {"problem": args.problem, "geometry_seed": args.geometry_seed}
    if args.command == "prepare":
        result = prepare(args.output_root, **selection)
    elif args.command == "run-initializations":
        result = run_initializations(args.output_root,
                                     INITIAL_CALLS if args.stop is None else args.stop,
                                     **selection)
    else:
        result = run_continuations(args.output_root,
                                   LAST_CALL if args.stop is None else args.stop,
                                   **selection)
    print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
