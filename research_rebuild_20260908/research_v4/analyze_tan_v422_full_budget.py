"""Score the completed 8192-call-per-arm comparison and actual validation.

All twelve 4096-response searches and all independent validation vectors are
checked before an analytic benchmark is constructed. Expected retention and
the actually returned set remain distinct scientific outcomes.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .analyze_tan_v418_prospective import _checkpoint_score, _hv
from .analyze_tan_v421_comparison import _policy_risk_score, _validation_score
from .run_tan_v422_full_budget import (
    ACTION_STREAM, ARM_CODES, INITIAL_CALLS, LAST_CALL, RESPONSE_STREAM,
    TERMINAL_STREAM, PROBLEM_CODES, _protocol, _check_decision, _query_record,
    _panel_designs, _shared_rows,
)
from .tan_stress_benchmarks import TanStressBenchmark
from .validate_tan_v422_full_budget import (
    OUTPUT, PROBLEMS, SEEDS, POLICIES, SEARCH_CALLS, N_VALIDATION,
    VALIDATION_STREAM, CUTOFF, _domain, _folder, _read,
    checked_validation_result,
)


CHECKPOINTS = (128, 512, 1024, 2048, 4096)
COMPUTE_PARTS = ("fit", "candidate", "selection", "evaluation")
VALIDATION_CALLS_UPPER = 49152
TOTAL_CALLS_UPPER = 97536
LOGICAL_CALLS_UPPER_PER_ARM = 8192


def _no_open_attempts(folder):
    if list(folder.glob("pending_*.json")) or list(folder.glob("failure_*.json")):
        raise ValueError("search has a failed or unresolved physical call")


def _runtime_cost(folder):
    """Read small resource records; absent records are unavailable, never zero."""
    path = folder / "runtime_segments.jsonl"
    if not path.exists():
        return {"recorded_process_wall_seconds": None,
                "recorded_peak_working_set_bytes": None, "runtime_segments": 0}
    seconds, peak, segments, lower_bound = 0., 0, 0, False
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            elapsed = float(row["elapsed_seconds"])
            measured_peak = int(row["peak_working_set_bytes"])
            if not np.isfinite(elapsed) or elapsed < 0. or measured_peak < 0:
                raise ValueError("invalid recorded computational cost")
            seconds += elapsed
            peak = max(peak, measured_peak)
            segments += 1
            lower_bound |= row.get("elapsed_seconds_is_lower_bound", False)
    return {"recorded_process_wall_seconds": seconds if segments else None,
            "recorded_peak_working_set_bytes": peak if segments else None,
            "runtime_segments": segments,
            "wall_seconds_is_lower_bound": lower_bound,
            "wall_time_scope": "sum of this arm's recorded process segments, including checkpoint fitting and I/O"}


def _checked_arm(folder, shared, domain, problem, seed, policy):
    """Check and summarize each decision once without retaining candidate arrays."""
    branch = folder / policy
    _no_open_attempts(branch)
    rows = list(shared)
    visited = {tuple(row["design"]) for row in rows}
    compute = {part: 0. for part in COMPUTE_PARTS}
    allocation = {"new_learning_calls": 0, "repeat_learning_calls": 0,
                  "all_zero_kg_fallback_decisions": 0}
    if len(list(branch.glob("response_*.json"))) != LAST_CALL-INITIAL_CALLS:
        raise ValueError("all full-budget search arms must finish before scientific scoring")
    for call in range(INITIAL_CALLS+1, LAST_CALL+1):
        decision = _read(branch / f"decision_{call}.json")
        design = _check_decision(decision, domain, problem, seed, policy, call-1, visited)
        query = _read(branch / f"shadow_{call}.json")
        response = _read(branch / f"response_{call}.json")
        if (query != _query_record(call-1, decision, policy, visited)
                or response["call"] != call or response["design"] != design
                or response["response_stream"] != RESPONSE_STREAM
                or response["physical_code"] != ARM_CODES[policy]
                or len(response["response"]) != 3
                or not np.isfinite(response["response"]).all()):
            raise ValueError("saved search response differs from its pre-response action")
        risk = query["points"][0][policy]
        if (not np.isfinite([risk["p_hat"], risk["Q"]]).all()
                or not 0 <= risk["p_hat"] <= 1 or not 0 <= risk["Q"] <= 1):
            raise ValueError("invalid pre-response risk prediction")
        for part in COMPUTE_PARTS:
            seconds = float(decision["seconds"][part])
            if not np.isfinite(seconds) or seconds < 0.:
                raise ValueError("invalid decision computational cost")
            compute[part] += seconds
        allocation[f"{decision['selected_type']}_learning_calls"] += 1
        allocation["all_zero_kg_fallback_decisions"] += int(
            decision["acquisition"]["fallback_triggered"])
        rows.append({key: response[key] for key in ("call", "design", "response")})
        visited.add(tuple(design))
    compute["total"] = sum(compute.values())
    return rows, {**allocation, "decision_compute_seconds": compute,
                  "recorded_search_runtime": _runtime_cost(branch)}


def _checked_checkpoints(folder, geometry, domain, problem, seed, policy, rows):
    recommendations, shadows = {}, {}
    expected_panel = [list(point) for point in _panel_designs(geometry, domain)]
    for checkpoint in CHECKPOINTS:
        recommendation = _read(folder / policy / f"recommendation_{checkpoint}.json")
        prefix = rows[:checkpoint]
        visited = list(dict.fromkeys(tuple(row["design"]) for row in prefix))
        indices = recommendation["recommended_indices"]
        if (recommendation["response_prefix"] != prefix
                or recommendation["checkpoint"] != checkpoint
                or recommendation["training_responses"] != checkpoint
                or recommendation.get("risk_policy", "G0") != policy
                or recommendation["terminal_stream"] != TERMINAL_STREAM
                or recommendation["problem_code"] != PROBLEM_CODES[problem]
                or recommendation["geometry_seed"] != seed
                or recommendation["reference"] != list(_protocol(problem, seed)["reference"])
                or recommendation["nominal_validation_replications"] != N_VALIDATION
                or recommendation["max_selected"] != 8
                or recommendation["validation_cutoff_used_in_working_rule"] != CUTOFF
                or recommendation["visited_designs"] != [list(point) for point in visited]
                or len(indices) > 8 or len(set(indices)) != len(indices)
                or any(type(index) is not int or not 0 <= index < len(visited) for index in indices)
                or recommendation["recommended_designs"] != [list(visited[index]) for index in indices]):
            raise ValueError("terminal recommendation differs from its exact search prefix")
        shadow = _read(folder / policy / f"shadow_terminal_{checkpoint}.json")
        if (shadow["phase"] != "checkpoint" or shadow["arm"] != policy
                or shadow["training_responses"] != checkpoint
                or shadow["selected_design"] is not None
                or [point["design"] for point in shadow["points"]] != expected_panel):
            raise ValueError("fixed-panel prediction differs from its search checkpoint")
        visited_set = set(visited)
        for point in shadow["points"]:
            values = point[policy]
            if (point["visited"] != (tuple(point["design"]) in visited_set)
                    or not np.isfinite([values[key] for key in ("p_hat", "Q", "mean_q95")]).all()
                    or not 0 <= values["p_hat"] <= 1 or not 0 <= values["Q"] <= 1):
                raise ValueError("invalid checkpoint risk prediction or visited status")
        recommendations[checkpoint], shadows[checkpoint] = recommendation, shadow
    return recommendations, shadows


def _checked_experiment(output):
    """Use discrete record identities only; this stage constructs no benchmark."""
    output = Path(output)
    completion = _read(output / "validation_completion.json")
    n_blocks, n_arms = len(PROBLEMS)*len(SEEDS), len(PROBLEMS)*len(SEEDS)*len(POLICIES)
    if (completion["arms"] != n_arms or completion["search_completed_calls"] != SEARCH_CALLS
            or completion["failed_or_unresolved_calls"] != 0
            or completion["validation_stream"] != VALIDATION_STREAM):
        raise ValueError("all independent validation jobs must finish before scientific scoring")
    search_completion = _read(output / "completion.json")
    expected_search = {"blocks": n_blocks, "arms_per_block": len(POLICIES),
                       "shared_calls": INITIAL_CALLS*n_blocks,
                       "learning_calls": (LAST_CALL-INITIAL_CALLS)*n_arms,
                       "actual_search_calls": SEARCH_CALLS, "terminal_validation_calls": 0,
                       "unresolved_attempts": 0, "response_stream": RESPONSE_STREAM}
    if search_completion != expected_search:
        raise ValueError("search completion accounting differs from full budget")
    experiment = []
    for problem in PROBLEMS:
        for seed in SEEDS:
            folder = output / f"{problem}_{seed}"
            protocol = _read(folder / "protocol.json")
            if protocol != _protocol(problem, seed):
                raise ValueError("saved full-budget protocol differs from fixed comparison")
            domain, geometry = _domain(problem), _read(folder / "geometry.json")
            shared = _shared_rows(folder, geometry)
            _no_open_attempts(folder / "shared")
            if len(shared) != INITIAL_CALLS:
                raise ValueError("complete shared initialization missing")
            for policy in POLICIES:
                rows, summary = _checked_arm(folder, shared, domain, problem, seed, policy)
                recommendations, shadows = _checked_checkpoints(
                    folder, geometry, domain, problem, seed, policy, rows)
                item = {"problem": problem, "geometry_seed": seed, "policy": policy,
                        "recommendation": recommendations[LAST_CALL], "reference": protocol["reference"]}
                validation_folder = _folder(output, item)
                if _read(validation_folder / "input.json") != item:
                    raise ValueError("validation input differs from frozen full-budget recommendation")
                result = checked_validation_result(output, item)
                if _read(validation_folder / "validation_result.json") != result:
                    raise ValueError("saved returned set differs from independent validation vectors")
                experiment.append({**item, "validation": result,
                                   "recommendations": recommendations, "shadows": shadows,
                                   "panel_size": len(geometry["panel"]), "search_summary": summary})
    calls = sum(item["validation"]["physical_completed_calls"] for item in experiment)
    if (completion["validation_completed_calls"] != calls
            or completion["validation_attempted_calls"] != calls
            or completion["total_attempted_calls"] != SEARCH_CALLS+calls
            or calls > VALIDATION_CALLS_UPPER or SEARCH_CALLS+calls > TOTAL_CALLS_UPPER):
        raise ValueError("physical accounting differs from complete validation-vector ledger")
    return experiment, completion


def analyze(output=OUTPUT):
    experiment, completion = _checked_experiment(output)
    # All search and validation records passed before analytic truth is opened.
    arms = []
    for item in experiment:
        problem, policy = item["problem"], item["policy"]
        benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
        reference = item["reference"]
        front_hv = _hv(benchmark.reference_designs(), benchmark, reference)
        if front_hv <= 0.:
            raise ValueError("analytic feasible reference front has zero hypervolume")
        checkpoints = {str(checkpoint): _checkpoint_score(
            recommendation, recommendation["response_prefix"], benchmark, reference, front_hv)
            for checkpoint, recommendation in item["recommendations"].items()}
        risk_scores = {}
        for checkpoint, shadow in item["shadows"].items():
            panel = shadow["points"][-item["panel_size"]:]
            axis = shadow["points"][:-item["panel_size"]]
            risk_scores[str(checkpoint)] = {
                "fixed_panel": _policy_risk_score(panel, policy, benchmark),
                "fixed_panel_unvisited": _policy_risk_score([point for point in panel if not point["visited"]], policy, benchmark),
                "axis_unvisited": _policy_risk_score([point for point in axis if not point["visited"]], policy, benchmark)}
        calls = item["recommendation"]["response_prefix"]
        learning = calls[INITIAL_CALLS:]
        unique = dict.fromkeys(tuple(row["design"]) for row in learning)
        true_probabilities = {design: benchmark.violation_probability(design) for design in unique}
        arms.append({"problem": problem, "geometry_seed": item["geometry_seed"], "policy": policy,
                     "logical_search_calls": len(calls), "physical_learning_calls": len(learning),
                     "logical_total_calls_upper": LOGICAL_CALLS_UPPER_PER_ARM,
                     "logical_actual_calls_including_shared_initialization": len(calls)+item["validation"]["physical_completed_calls"],
                     "checkpoints": checkpoints, "risk_checkpoints": risk_scores,
                     "actual_validation": _validation_score(item["validation"], benchmark, reference, front_hv),
                     "learning_queries_true_p_above_005": sum(true_probabilities[tuple(row["design"])] > .05 for row in learning),
                     "learning_queries_true_p_above_010": sum(true_probabilities[tuple(row["design"])] > .10 for row in learning),
                     **item["search_summary"]})
    pairs = []
    for problem in PROBLEMS:
        for seed in SEEDS:
            pair = {row["policy"]: row for row in arms
                    if (row["problem"], row["geometry_seed"]) == (problem, seed)}
            expected = {policy: row["checkpoints"][str(LAST_CALL)][
                "recommended_expected_true_feasible_hv_ratio_after_validation"] for policy, row in pair.items()}
            actual = {policy: row["actual_validation"]["actual_returned_true_feasible_hv_ratio"]
                      for policy, row in pair.items()}
            pairs.append({"problem": problem, "geometry_seed": seed,
                          "recommended_expected_hv_ratio": expected,
                          "G1_minus_G0_recommended_expected_hv_ratio": expected["G1"]-expected["G0"],
                          "actual_returned_true_feasible_hv_ratio": actual,
                          "G1_minus_G0_actual_returned_hv_ratio": actual["G1"]-actual["G0"]})
    return {"physical_accounting": {
                "shared_initial_calls": INITIAL_CALLS*len(PROBLEMS)*len(SEEDS),
                "learning_calls": (LAST_CALL-INITIAL_CALLS)*len(arms),
                "search_completed_calls": SEARCH_CALLS,
                "validation_completed_calls": completion["validation_completed_calls"],
                "validation_attempted_calls": completion["validation_attempted_calls"],
                "failed_or_unresolved_calls": completion["failed_or_unresolved_calls"],
                "total_attempted_calls": completion["total_attempted_calls"],
                "planned_total_calls_upper": TOTAL_CALLS_UPPER},
            "arms": arms, "paired_blocks": pairs,
            "logical_budget_upper_per_arm": LOGICAL_CALLS_UPPER_PER_ARM,
            "primary_measure": "recommended expected true-feasible hypervolume after independent binomial validation",
            "validation_replications_per_design": N_VALIDATION, "validation_cutoff": CUTOFF,
            "family_error_scope": "one terminal set with at most eight designs in one search arm",
            "benchmark_scope": "controlled heteroscedastic Gaussian extensions of Tan's three discrete problems",
            "inference_scope": "six prospectively specified development blocks; two independent response trajectories per block; descriptive evidence",
            "actual_validation_scope": "independent physical complete-vector responses; no validation data enter search"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=OUTPUT)
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()
    result = analyze(args.output_root)
    path = args.json_output or args.output_root / "analysis.json"
    with path.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"physical_accounting": result["physical_accounting"],
                      "expected_hv_4096": [pair["recommended_expected_hv_ratio"]
                                            for pair in result["paired_blocks"]]}))


if __name__ == "__main__":
    main()
