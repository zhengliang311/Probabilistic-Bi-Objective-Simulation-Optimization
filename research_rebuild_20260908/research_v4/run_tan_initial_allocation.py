"""Prospective Tan comparison of 16x8 and two 32x4 initial allocations.

``prepare-all`` fixes geometry without simulation. ``run-initializations``
and ``run-continuations`` are the only commands that call the simulator.
Every attempted response has an earlier saved schedule or model decision.
"""

import argparse
import json
from math import isfinite
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import ndtr, ndtri

from .adaptive_b_g0_step import _StandardizedG0Risk, _history, choose_next_action
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import _arrays, _json
from .objective_models import fit_objective
from .risk_model import fit_risk
from .run_tan_search import REFERENCES
from .tan_stress_benchmarks import TanStressBenchmark


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_initial_allocation_20261004"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026100413, 2026100414)
BLOCKS = tuple((problem, seed) for problem in PROBLEMS for seed in SEEDS)
ARMS = ("A", "B", "C")
ARM_CODES = {"A": 1, "B": 2, "C": 3}
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
RESPONSE_STREAM = 20261004
ACTION_STREAM = 20261005
GEOMETRY_STREAM = 20261006
BANK_SIZE = 4096
LAST_CALL = 160


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, default=_json)
        stream.write("\n")


def _save_or_match(path, value):
    if path.exists():
        if _read(path) != value:
            raise ValueError(f"saved record differs from fixed experiment: {path}")
    else:
        _write_new(path, value)


def block_dir(problem, seed, output_root=OUTPUT_ROOT):
    return Path(output_root) / f"{problem}_{seed}"


def _integer_geometry(domain, points, problem):
    scale = 30 if problem == "RZDT5" else 100
    factors = np.asarray([scale // hi for _, hi in domain.bounds], dtype=np.int64)
    return np.asarray(points, dtype=np.int64) * factors


def _maximin_new(domain, bank, problem):
    """Greedy exact squared normalized distance; tied designs use lexical order."""
    coordinates = _integer_geometry(domain, bank, problem)
    available = np.arange(32, len(bank))
    distance = ((coordinates[available, None, :] - coordinates[None, :16, :]) ** 2).sum(axis=2)
    minimum = distance.min(axis=1)
    chosen = []
    for _ in range(16):
        greatest = int(minimum.max())
        tied = np.flatnonzero(minimum == greatest)
        index = min((int(k) for k in tied), key=lambda k: bank[int(available[k])])
        bank_index = int(available[index])
        chosen.append(bank[bank_index])
        new_distance = ((coordinates[available] - coordinates[bank_index]) ** 2).sum(axis=1)
        minimum = np.minimum(minimum, new_distance)
        minimum[index] = -1
    return tuple(chosen)


def _geometry(problem, seed):
    domain = TanStressBenchmark(problem, "heteroscedastic_gaussian").domain
    rng = np.random.default_rng(np.random.SeedSequence(
        [GEOMETRY_STREAM, PROBLEM_CODES[problem], seed]))
    bank, seen = [], set()
    while len(bank) < BANK_SIZE:
        point = domain.sample(rng)
        if point not in seen:
            seen.add(point)
            bank.append(point)
    common = tuple(bank[:16])
    b_new = tuple(bank[16:32])
    c_new = _maximin_new(domain, bank, problem)
    c_new_set = set(c_new)
    panel = [point for point in bank[32:] if point not in c_new_set][:256]
    shared = tuple(point for point in common for _ in range(4))
    schedules = {
        "A": shared + tuple(point for point in common for _ in range(4)),
        "B": shared + tuple(point for point in b_new for _ in range(4)),
        "C": shared + tuple(point for point in c_new for _ in range(4)),
    }
    return {"bank": [list(point) for point in bank],
            "common": [list(point) for point in common],
            "B_new": [list(point) for point in b_new],
            "C_new": [list(point) for point in c_new],
            "panel": [list(point) for point in panel],
            "shared_schedule": [list(point) for point in shared],
            "initial_schedules": {arm: [list(point) for point in schedule]
                                  for arm, schedule in schedules.items()}}


def _selected_blocks(problem=None, geometry_seed=None):
    if (problem is None) != (geometry_seed is None):
        raise ValueError("--problem and --geometry-seed must be supplied together")
    if problem is None:
        return BLOCKS
    pair = (problem, geometry_seed)
    if pair not in BLOCKS:
        raise ValueError("unknown problem and geometry-seed block")
    return (pair,)


def prepare_all(output_root=OUTPUT_ROOT, *, problem=None, geometry_seed=None):
    """Save selected complete response-independent geometry schedules."""
    selected = _selected_blocks(problem, geometry_seed)
    for problem, seed in selected:
        folder = block_dir(problem, seed, output_root)
        protocol = {"problem": problem, "geometry_seed": seed,
                    "reference": list(REFERENCES[problem]),
                    "regime": "heteroscedastic_gaussian",
                    "geometry_stream": GEOMETRY_STREAM,
                    "response_stream": RESPONSE_STREAM,
                    "action_stream": ACTION_STREAM,
                    "bank_size": BANK_SIZE, "shared_calls": 64,
                    "arm_initial_calls": 64, "continuation_calls_per_arm": 32,
                    "arm_codes": ARM_CODES}
        _save_or_match(folder / "protocol.json", protocol)
        _save_or_match(folder / "geometry.json", _geometry(problem, seed))
    return {"blocks": len(selected), "bank_size_each": BANK_SIZE,
            "new_physical_calls": 0,
            "initialization_calls_planned": 256*len(selected),
            "total_calls_planned": 352*len(selected)}


def _context(problem, seed, output_root):
    folder = block_dir(problem, seed, output_root)
    protocol = _read(folder / "protocol.json")
    if (protocol["problem"] != problem or protocol["geometry_seed"] != seed
            or protocol["response_stream"] != RESPONSE_STREAM
            or protocol["action_stream"] != ACTION_STREAM):
        raise ValueError("block protocol does not match the requested experiment")
    return folder, protocol, _read(folder / "geometry.json"), TanStressBenchmark(
        problem, "heteroscedastic_gaussian")


def _rows(path, schedule, start):
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if len(rows) > len(schedule):
        raise ValueError(f"more saved responses than scheduled: {path}")
    for k, row in enumerate(rows):
        if (row["call"] != start + k or row["design"] != schedule[k]
                or len(row["response"]) != 3
                or not all(isfinite(float(v)) for v in row["response"])):
            raise ValueError(f"response differs from saved schedule: {path}")
    return rows


def _rng(problem, seed, code, call):
    return np.random.default_rng(np.random.SeedSequence(
        [RESPONSE_STREAM, PROBLEM_CODES[problem], seed, code, call]))


def _simulate(folder, benchmark, problem, seed, code, call, design, response_path):
    """Reserve one complete-vector attempt; unresolved calls are never replayed."""
    folder.mkdir(parents=True, exist_ok=True)
    pending = folder / f"pending_{call}.json"
    if pending.exists():
        raise RuntimeError(f"unresolved physical attempt: {pending}")
    if response_path.suffix != ".jsonl" and response_path.exists():
        raise ValueError(f"response already exists for call {call}")
    _write_new(pending, {"call": call, "design": design,
                         "response_stream": RESPONSE_STREAM, "physical_code": code})
    try:
        response = benchmark.make_simulator(_rng(problem, seed, code, call))(design)
        if len(response) != 3 or not all(isfinite(float(v)) for v in response):
            raise ValueError("simulator returned an invalid complete vector")
    except Exception as exc:
        _write_new(folder / f"failure_{call}.json", {"call": call,
                   "design": design, "error": repr(exc)})
        raise
    row = {"call": call, "design": list(design),
           "response": [float(v) for v in response]}
    if response_path.suffix == ".jsonl":
        with response_path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row) + "\n")
            stream.flush()
    else:
        _write_new(response_path, {**row, "response_stream": RESPONSE_STREAM,
                                   "physical_code": code})
    pending.unlink()
    return row


def _run_scheduled(folder, benchmark, problem, seed, code, schedule, start, stop):
    path = folder / "responses.jsonl" if code == 0 else folder / "initial_responses.jsonl"
    rows = _rows(path, schedule, start)
    if stop < len(rows) or not 0 <= stop <= len(schedule):
        raise ValueError("stop must extend the completed schedule within 0..64")
    if list(folder.glob("pending_*.json")):
        raise RuntimeError(f"unresolved physical attempt in {folder}")
    for k in range(len(rows), stop):
        row = _simulate(folder, benchmark, problem, seed, code, start+k,
                        schedule[k], path)
        rows.append(row)
    return rows


def run_initializations(output_root=OUTPUT_ROOT, stop=64, *,
                        problem=None, geometry_seed=None):
    """Run a resumable 64-call prefix for shared and each arm in every block."""
    if type(stop) is not int or not 0 <= stop <= 64:
        raise ValueError("stop must be an integer in 0..64")
    selected = _selected_blocks(problem, geometry_seed)
    for selected_problem, selected_seed in selected:
        prepare_all(output_root, problem=selected_problem,
                    geometry_seed=selected_seed)
    counts = {"shared": 0, **{arm: 0 for arm in ARMS}}
    for problem, seed in selected:
        folder, _, geometry, benchmark = _context(problem, seed, output_root)
        shared = _run_scheduled(folder / "shared", benchmark, problem, seed, 0,
                                geometry["shared_schedule"], 1, stop)
        counts["shared"] += len(shared)
        # An arm's additional calls cannot precede its complete shared prefix.
        if len(shared) != 64:
            continue
        for arm in ARMS:
            suffix = geometry["initial_schedules"][arm][64:]
            rows = _run_scheduled(folder / arm, benchmark, problem, seed,
                                  ARM_CODES[arm], suffix, 65, stop)
            counts[arm] += len(rows)
    return {"response_stream": RESPONSE_STREAM, "completed_by_part": counts,
            "completed_physical_calls": sum(counts.values()),
            "planned_initialization_calls": 256*len(selected),
            "selected_blocks": [f"{problem}_{seed}" for problem, seed in selected]}


def _initial_history(folder, geometry, arm):
    shared = _rows(folder / "shared/responses.jsonl", geometry["shared_schedule"], 1)
    suffix = geometry["initial_schedules"][arm][64:]
    own = _rows(folder / arm / "initial_responses.jsonl", suffix, 65)
    if len(shared) != 64 or len(own) != 64:
        raise ValueError(f"{arm}: initial responses are incomplete")
    return shared + own


def _continuation_history(folder, geometry, arm, before_call, domain):
    rows = _initial_history(folder, geometry, arm)
    for call in range(129, before_call):
        decision = _read(folder / arm / f"decision_{call}.json")
        response = _read(folder / arm / f"response_{call}.json")
        design = list(domain.validate_design(decision["selected_design"]))
        if (decision["calls_before"] != call-1 or decision["allocation"] != arm
                or decision["response_stream"] != RESPONSE_STREAM
                or decision["candidate_pool"][decision["selected_pool_index"]] != design
                or response["call"] != call or response["design"] != design
                or response["physical_code"] != ARM_CODES[arm]
                or response["response_stream"] != RESPONSE_STREAM):
            raise ValueError(f"{arm}: response {call} differs from its saved decision")
        rows.append({"call": call, "design": design, "response": response["response"]})
    return rows


def _action_seed(seed, arm):
    return seed*10 + ARM_CODES[arm]


def _decision(folder, geometry, benchmark, problem, seed, arm, call):
    path = folder / arm / f"decision_{call}.json"
    rows = _continuation_history(folder, geometry, arm, call, benchmark.domain)
    if path.exists():
        decision = _read(path)
    else:
        decision = choose_next_action(
            rows, benchmark.domain, REFERENCES[problem], "G0",
            stream=ACTION_STREAM, problem_code=PROBLEM_CODES[problem],
            arm_seed=_action_seed(seed, arm))
        # Action integration and the physical simulator have different named streams.
        decision["response_stream"] = RESPONSE_STREAM
        decision["action_stream"] = ACTION_STREAM
        decision["action_seed"] = _action_seed(seed, arm)
        decision["geometry_seed"] = seed
        decision["allocation"] = arm
        _write_new(path, decision)
    if (decision["policy"] != "G0" or decision["allocation"] != arm
            or decision["calls_before"] != call-1
            or decision["response_stream"] != RESPONSE_STREAM
            or decision["action_stream"] != ACTION_STREAM
            or decision["action_seed"] != _action_seed(seed, arm)):
        raise ValueError(f"{arm}: saved call-{call} decision differs")
    return decision


def _posterior_safe(mean, variance):
    sd = np.sqrt(np.maximum(np.asarray(variance), 0.))
    return np.where(sd > 0.,
                    ndtr((ndtri(.05)-mean)/np.maximum(sd, 1e-300)),
                    (np.asarray(mean) <= ndtri(.05)).astype(float))


def _prediction_128(folder, geometry, benchmark, problem, seed, arm, decision):
    path = folder / arm / "prediction_128.json"
    if path.exists():
        saved = _read(path)
        if saved["candidate_pool"] != decision["candidate_pool"]:
            raise ValueError("saved prediction pool differs from call-129 decision")
        return saved
    started = perf_counter()
    rows = _initial_history(folder, geometry, arm)
    domain = benchmark.domain
    stats, observations = _history(rows, domain)
    _, x_train, counts, means, sse, violations = _arrays(stats, domain)
    objectives = [fit_objective(x_train, counts, means[:, j], sse[:, j],
                                residual=True, ard=False) for j in range(2)]
    binary = fit_risk(x_train, counts, violations, residual=False)
    response_designs = [observation.design for observation in observations]
    response_x = np.asarray([domain.normalize(point) for point in response_designs])
    response_g = np.asarray([observation.constraint for observation in observations])
    continuous = fit_constraint_risk(response_x, response_designs, response_g,
                                     residual=False, heteroscedastic=False)
    if not all(model.diagnostics["converged"]
               for model in (*objectives, binary, continuous)):
        raise RuntimeError("one or more prediction models did not converge")
    axis = [(value,) + (0,)*(domain.dimension-1) for value in domain.levels[0]]
    sections = {"axis": axis, "panel": geometry["panel"],
                "pool": decision["candidate_pool"]}
    result = {"problem": problem, "geometry_seed": seed, "allocation": arm,
              "response_stream": RESPONSE_STREAM, "training_responses": 128,
              "reference": list(REFERENCES[problem]),
              "candidate_pool": decision["candidate_pool"], "sections": {}}
    for name, designs in sections.items():
        x = np.asarray([domain.normalize(point) for point in designs])
        objective = [model.predict(x) for model in objectives]
        b = binary.predict(x)
        g0 = _StandardizedG0Risk(continuous).predict(x)
        physical_g0 = continuous.predict(x)
        result["sections"][name] = {
            "designs": [list(point) for point in designs],
            "objective_mean": np.column_stack([row["mean"] for row in objective]).tolist(),
            "objective_variance": np.column_stack(
                [row["latent_variance"] for row in objective]).tolist(),
            "b": {"next_event_violation_probability": b["probability"].tolist(),
                  "posterior_chance_feasibility_probability": _posterior_safe(
                      b["latent_mean"], b["latent_variance"]).tolist()},
            "g0": {"next_event_violation_probability": g0["probability"].tolist(),
                   "posterior_chance_feasibility_probability": _posterior_safe(
                       g0["latent_mean"], g0["latent_variance"]).tolist(),
                   "conditional_q95": (physical_g0["mean"] + ndtri(.95)*np.sqrt(
                       physical_g0["noise_variance"])).tolist()}}
    result["seconds"] = perf_counter() - started
    _write_new(path, result)
    return result


def _all_initializations_complete(output_root):
    blocks = []
    for problem, seed in BLOCKS:
        folder, _, geometry, benchmark = _context(problem, seed, output_root)
        if list(folder.glob("*/pending_*.json")):
            raise RuntimeError(f"unresolved physical attempt in {folder}")
        for arm in ARMS:
            _initial_history(folder, geometry, arm)
        blocks.append((folder, geometry, benchmark, problem, seed))
    return blocks


def _completed_continuations(folder, geometry, benchmark, arm):
    count = 0
    for call in range(129, 161):
        path = folder / arm / f"response_{call}.json"
        if path.exists():
            if call != 129 + count:
                raise ValueError(f"{arm}: continuation response gap")
            count += 1
    _continuation_history(folder, geometry, arm, 129+count, benchmark.domain)
    return count


def _maybe_global_completion(output_root):
    root = Path(output_root)
    if any(not (block_dir(problem, seed, root) / arm /
                "response_160.json").exists()
           for problem, seed in BLOCKS for arm in ARMS):
        return False
    if any(any(block_dir(problem, seed, root).glob("*/pending_*.json"))
           for problem, seed in BLOCKS):
        return False
    for folder, geometry, benchmark, _, _ in _all_initializations_complete(root):
        if any(_completed_continuations(folder, geometry, benchmark, arm) != 32
               for arm in ARMS):
            return False
    completion = {"blocks": 6, "arms_complete": 18, "shared_calls": 384,
                  "initial_arm_calls": 1152, "continuation_calls": 576,
                  "actual_physical_calls": 2112,
                  "response_stream": RESPONSE_STREAM, "unresolved_attempts": 0}
    try:
        _save_or_match(root / "completion.json", completion)
    except FileExistsError:
        # Another block can finish at the same instant and write this record.
        if _read(root / "completion.json") != completion:
            raise
    return True


def run_continuations(output_root=OUTPUT_ROOT, stop=160, *,
                      problem=None, geometry_seed=None):
    """Save all first decisions/predictions, then resume equal 32-call arms."""
    if type(stop) is not int or not 129 <= stop <= LAST_CALL:
        raise ValueError("stop must be an integer in 129..160")
    selected = set(_selected_blocks(problem, geometry_seed))
    blocks = [block for block in _all_initializations_complete(output_root)
              if (block[3], block[4]) in selected]
    # Within each selected block, no arm receives a continuation response
    # before all three pre-response predictions and first decisions are saved.
    for folder, geometry, benchmark, problem, seed in blocks:
        for arm in ARMS:
            decision = _decision(folder, geometry, benchmark, problem, seed, arm, 129)
            _prediction_128(folder, geometry, benchmark, problem, seed, arm, decision)
    counts = {arm: 0 for arm in ARMS}
    for folder, geometry, benchmark, problem, seed in blocks:
        for arm in ARMS:
            arm_folder = folder / arm
            if list(arm_folder.glob("pending_*.json")):
                raise RuntimeError(f"{arm}: unresolved physical attempt")
            completed = _completed_continuations(folder, geometry, benchmark, arm)
            for call in range(129+completed, stop+1):
                decision = _decision(folder, geometry, benchmark, problem, seed, arm, call)
                design = list(benchmark.domain.validate_design(decision["selected_design"]))
                _simulate(arm_folder, benchmark, problem, seed, ARM_CODES[arm],
                          call, design, arm_folder / f"response_{call}.json")
                completed += 1
            counts[arm] += completed
    result = {"response_stream": RESPONSE_STREAM,
              "selected_blocks": [f"{p}_{s}" for p, s in BLOCKS if (p, s) in selected],
              "initialization_physical_calls_in_selected_blocks": 256*len(selected),
              "continuation_calls_by_arm": counts,
              "physical_calls_in_selected_blocks": 256*len(selected)+sum(counts.values()),
              "last_requested_call": stop}
    if stop == LAST_CALL:
        result["global_complete"] = _maybe_global_completion(output_root)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare-all", "run-initializations",
                                           "run-continuations"))
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--stop", type=int)
    parser.add_argument("--problem", choices=PROBLEMS)
    parser.add_argument("--geometry-seed", type=int)
    args = parser.parse_args()
    if args.command == "prepare-all":
        result = prepare_all(args.output_root, problem=args.problem,
                             geometry_seed=args.geometry_seed)
    elif args.command == "run-initializations":
        result = run_initializations(args.output_root,
                                     stop=64 if args.stop is None else args.stop,
                                     problem=args.problem, geometry_seed=args.geometry_seed)
    else:
        result = run_continuations(args.output_root,
                                   stop=160 if args.stop is None else args.stop,
                                   problem=args.problem, geometry_seed=args.geometry_seed)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
