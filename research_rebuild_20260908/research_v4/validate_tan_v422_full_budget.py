"""Independent complete-vector validation after all full-budget v4.22 searches.

The saved terminal recommendation is fixed before validation. Each design has
512 independent vector responses and is retained when at most 13 have G > 0.
Only the black-box simulator callable is used; validation does not update search.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .discrete import DiscreteDomain
from .problem import Observation
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import validation_cutoff


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs/tan_v422_full_budget_20260930"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026100423, 2026100424)
POLICIES = ("G0", "G1")
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
POLICY_CODES = {"G0": 1, "G1": 2}
VALIDATION_STREAM = 20261206
N_VALIDATION = 512
MAX_SELECTED = 8
CUTOFF = validation_cutoff(N_VALIDATION, .05, .05, MAX_SELECTED)
SEARCH_CALLS = 48384
SEARCH_ENDPOINT = 4096


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def _save_or_match(path, value):
    if Path(path).exists():
        if _read(path) != value:
            raise ValueError(f"saved validation input differs: {path}")
    else:
        _write_new(path, value)


def _domain(problem):
    return DiscreteDomain((range(31),) + (range(6),) * 4 if problem == "RZDT5"
                          else (range(101),) * 5)


def _search_inputs(output):
    # The producer's read-only check covers all twelve completed search arms,
    # decisions, query predictions and all five exact-prefix recommendations.
    from .run_tan_v422_full_budget import preflight_completed_search
    preflight_completed_search(output)
    inputs = []
    for problem in PROBLEMS:
        for seed in SEEDS:
            block = Path(output) / f"{problem}_{seed}"
            protocol = _read(block / "protocol.json")
            for policy in POLICIES:
                recommendation = _read(block / policy / f"recommendation_{SEARCH_ENDPOINT}.json")
                designs = recommendation["recommended_designs"]
                if (recommendation["checkpoint"] != SEARCH_ENDPOINT
                        or recommendation["training_responses"] != SEARCH_ENDPOINT
                        or len(designs) > MAX_SELECTED
                        or recommendation["nominal_validation_replications"] != N_VALIDATION
                        or recommendation["validation_cutoff_used_in_working_rule"] != CUTOFF
                        or protocol["validation_stream"] != VALIDATION_STREAM):
                    raise ValueError("terminal validation settings differ from saved search")
                inputs.append({"problem": problem, "geometry_seed": seed, "policy": policy,
                               "recommendation": recommendation,
                               "reference": protocol["reference"]})
    return inputs


def _selected_inputs(inputs, *, problem=None, geometry_seed=None, policy=None):
    if (problem is None) != (geometry_seed is None):
        raise ValueError("problem and geometry seed must be supplied together")
    return [item for item in inputs if
            (problem is None or (item["problem"], item["geometry_seed"]) ==
             (problem, geometry_seed)) and (policy is None or item["policy"] == policy)]


def _folder(output, item):
    return Path(output) / f"{item['problem']}_{item['geometry_seed']}" / item["policy"] / "validation"


def _prepare_inputs(output, inputs):
    _save_or_match(Path(output) / "validation_protocol.json", {
        "validation_stream": VALIDATION_STREAM, "replications_per_design": N_VALIDATION,
        "max_selected": MAX_SELECTED, "alpha": .05, "family_error_probability": .05,
        "family_error_scope": "one terminal set with at most eight designs in one search arm",
        "violation_cutoff": CUTOFF, "planned_search_calls": SEARCH_CALLS,
        "planned_validation_calls_upper": 49152, "planned_total_calls_upper": 97536,
        "policy_codes": POLICY_CODES,
        "rng_scheme": ["validation_stream", "problem_code", "geometry_seed",
                       "policy_code", "design_coordinates", "one_based_replication"],
        "physical_random_streams": "independent across policies, designs and replications"})
    for item in inputs:
        _save_or_match(_folder(output, item) / "input.json", item)


def prepare(output=OUTPUT, *, problem=None, geometry_seed=None, policy=None):
    inputs = _selected_inputs(_search_inputs(output), problem=problem,
                              geometry_seed=geometry_seed, policy=policy)
    _prepare_inputs(output, inputs)
    return {"arms": len(inputs), "recommended_designs": sum(
        len(item["recommendation"]["recommended_designs"]) for item in inputs),
        "new_physical_calls": 0}


def validation_rng(problem, seed, policy, design, replication):
    """One independent full-vector response stream for each validation identity."""
    return np.random.default_rng(np.random.SeedSequence([
        VALIDATION_STREAM, PROBLEM_CODES[problem], int(seed), POLICY_CODES[policy],
        *map(int, design), int(replication)]))


def _simulator(problem, rng):
    return TanStressBenchmark(problem, "heteroscedastic_gaussian").make_simulator(rng)


def _responses(path):
    if not Path(path).exists():
        return []
    return [json.loads(line) for line in Path(path).read_text(
        encoding="utf-8").splitlines()]


def _summary(design, rows, cutoff):
    values = np.asarray([row["response"] for row in rows], dtype=float)
    violations = int(np.count_nonzero(values[:, 2] > 0))
    return {"design": list(design), "replications": len(rows), "violations": violations,
            "mean_response": values.mean(axis=0).tolist(), "accepted": violations <= cutoff,
            "attempted_physical_calls": len(rows), "completed_physical_calls": len(rows)}


def _validate_design(folder, item, index, design, *, replications=N_VALIDATION,
                     cutoff=CUTOFF, simulator_factory=_simulator):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    design = _domain(item["problem"]).validate_design(design)
    raw_path = folder / f"responses_{index}.jsonl"
    pending = folder / f"pending_{index}.json"
    failed = folder / f"failure_{index}.json"
    rows = _responses(raw_path)
    for number, row in enumerate(rows, 1):
        if (row["replication"] != number or row["design"] != list(design)
                or row["validation_stream"] != VALIDATION_STREAM
                or row["policy_code"] != POLICY_CODES[item["policy"]]):
            raise ValueError("saved validation response identity differs")
        Observation(design, tuple(row["response"][:2]), row["response"][2])
    if pending.exists():
        attempt = _read(pending)
        if attempt["replication"] <= len(rows):
            pending.unlink()  # Already saved complete response: reconcile without another call.
        else:
            raise RuntimeError("unresolved validation attempt will not be repeated")
    if failed.exists():
        raise RuntimeError("failed validation attempt will not be repeated")
    for number in range(len(rows) + 1, replications + 1):
        identity = {"replication": number, "design": list(design),
                    "validation_stream": VALIDATION_STREAM,
                    "problem": item["problem"], "geometry_seed": item["geometry_seed"],
                    "policy": item["policy"], "policy_code": POLICY_CODES[item["policy"]]}
        call = simulator_factory(item["problem"], validation_rng(
            item["problem"], item["geometry_seed"], item["policy"], design, number))
        _write_new(pending, identity)
        try:
            observation = Observation(design, tuple((response := call(design))[:2]), response[2])
            row = {**identity, "response": [*observation.objectives, observation.constraint]}
            with raw_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")
                handle.flush()
        except Exception as error:
            _write_new(failed, {**identity, "error_type": type(error).__name__, "error": str(error)})
            raise
        rows.append(row)
        pending.unlink()
    summary = _summary(design, rows, cutoff)
    _save_or_match(folder / f"summary_{index}.json", summary)
    return summary


def checked_validation_result(output, item):
    """Recompute recorded summaries from every saved complete-vector response."""
    folder = _folder(output, item)
    if list(folder.glob("pending_*.json")) or list(folder.glob("failure_*.json")):
        raise ValueError("terminal validation has an unresolved or failed physical attempt")
    points = []
    for index, design in enumerate(item["recommendation"]["recommended_designs"]):
        rows = _responses(folder / f"responses_{index}.jsonl")
        if len(rows) != N_VALIDATION:
            raise ValueError("independent terminal validation requires 512 complete responses per design")
        for number, row in enumerate(rows, 1):
            if (row["replication"] != number or row["design"] != design
                    or row["validation_stream"] != VALIDATION_STREAM
                    or row["problem"] != item["problem"]
                    or row["geometry_seed"] != item["geometry_seed"]
                    or row["policy"] != item["policy"]
                    or row["policy_code"] != POLICY_CODES[item["policy"]]
                    or len(row["response"]) != 3 or not np.isfinite(row["response"]).all()):
                raise ValueError("independent validation response differs from saved identity")
        summary = _summary(design, rows, CUTOFF)
        if _read(folder / f"summary_{index}.json") != summary:
            raise ValueError("validation summary differs from full-vector responses")
        points.append(summary)
    result = {"problem": item["problem"], "geometry_seed": item["geometry_seed"],
              "policy": item["policy"], "validation_stream": VALIDATION_STREAM,
              "recommended_designs": item["recommendation"]["recommended_designs"],
              "replications_per_design": N_VALIDATION, "violation_cutoff": CUTOFF,
              "points": points, "accepted_designs": [p["design"] for p in points if p["accepted"]],
              "physical_completed_calls": N_VALIDATION * len(points),
              "physical_attempted_calls": N_VALIDATION * len(points), "failed_or_unresolved_calls": 0}
    return result


def run(output=OUTPUT, *, problem=None, geometry_seed=None, policy=None):
    all_inputs = _search_inputs(output)
    selected = _selected_inputs(all_inputs, problem=problem, geometry_seed=geometry_seed, policy=policy)
    _prepare_inputs(output, selected)
    for item in selected:
        folder = _folder(output, item)
        for index, design in enumerate(item["recommendation"]["recommended_designs"]):
            _validate_design(folder, item, index, design)
        result = checked_validation_result(output, item)
        _save_or_match(folder / "validation_result.json", result)
        print(json.dumps({"problem": item["problem"], "geometry_seed": item["geometry_seed"],
                          "policy": item["policy"], "validation_calls": result["physical_completed_calls"],
                          "accepted": len(result["accepted_designs"])}), flush=True)
    if all((_folder(output, item) / "validation_result.json").exists() for item in all_inputs):
        results = [checked_validation_result(output, item) for item in all_inputs]
        calls = sum(result["physical_completed_calls"] for result in results)
        _save_or_match(Path(output) / "validation_completion.json", {
            "arms": 12, "search_completed_calls": SEARCH_CALLS,
            "validation_completed_calls": calls, "validation_attempted_calls": calls,
            "failed_or_unresolved_calls": 0, "total_attempted_calls": SEARCH_CALLS + calls,
            "validation_stream": VALIDATION_STREAM})
    return {"arms": len(selected), "validation_completed_calls": sum(
        N_VALIDATION * len(item["recommendation"]["recommended_designs"]) for item in selected)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "run"))
    parser.add_argument("--output-root", type=Path, default=OUTPUT)
    parser.add_argument("--problem", choices=PROBLEMS)
    parser.add_argument("--geometry-seed", type=int, choices=SEEDS)
    parser.add_argument("--policy", choices=POLICIES)
    args = parser.parse_args()
    print(json.dumps((prepare if args.command == "prepare" else run)(
        args.output_root, problem=args.problem, geometry_seed=args.geometry_seed, policy=args.policy)))


if __name__ == "__main__":
    main()
