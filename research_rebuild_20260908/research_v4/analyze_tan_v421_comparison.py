"""Post-experiment scientific scoring of G0/G1 searches and actual validation.

Every search prefix and every independent validation vector is checked before
opening analytic benchmark truth. Binomial expectations and realized retained
sets are reported separately.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtri

from .analyze_tan_v418_prospective import _checkpoint_score, _hv
from .tan_stress_benchmarks import TanStressBenchmark
from .validate_tan_v421_comparison import (
    OUTPUT, PROBLEMS, SEEDS, POLICIES, SEARCH_CALLS, N_VALIDATION,
    VALIDATION_STREAM, CUTOFF, _folder, _read, _search_inputs,
    checked_validation_result,
)


CHECKPOINTS = (128, 160, 192)


def _checked_experiment(output):
    inputs = _search_inputs(output)
    completion = _read(Path(output) / "validation_completion.json")
    if (completion["arms"] != 12 or completion["search_completed_calls"] != SEARCH_CALLS
            or completion["failed_or_unresolved_calls"] != 0
            or completion["validation_stream"] != VALIDATION_STREAM):
        raise ValueError("all independent validation jobs must finish before scientific scoring")
    experiment = []
    for item in inputs:
        folder = _folder(output, item)
        if _read(folder / "input.json") != item:
            raise ValueError("actual validation input differs from frozen terminal recommendation")
        result = checked_validation_result(output, item)
        if _read(folder / "validation_result.json") != result:
            raise ValueError("saved returned set differs from complete independent validation responses")
        block = Path(output) / f"{item['problem']}_{item['geometry_seed']}"
        arm = block / item["policy"]
        recommendations = {checkpoint: _read(arm / f"recommendation_{checkpoint}.json")
                           for checkpoint in CHECKPOINTS}
        shadows = {checkpoint: _read(arm / f"shadow_terminal_{checkpoint}.json")
                   for checkpoint in CHECKPOINTS}
        geometry = _read(block / "geometry.json")
        for checkpoint, shadow in shadows.items():
            if (shadow["phase"] != "checkpoint" or shadow["arm"] != item["policy"]
                    or shadow["training_responses"] != checkpoint
                    or shadow["selected_design"] is not None):
                raise ValueError("fixed-panel risk prediction is not tied to its search prefix")
            panel_size = len(geometry["panel"])
            if [point["design"] for point in shadow["points"][-panel_size:]] != geometry["panel"]:
                raise ValueError("saved checkpoint does not use the fixed independent geometric panel")
            visited = set(map(tuple, recommendations[checkpoint]["visited_designs"]))
            for point in shadow["points"]:
                values = point[item["policy"]]
                if (point["visited"] != (tuple(point["design"]) in visited)
                        or not np.isfinite([values[key] for key in ("p_hat", "Q", "mean_q95")]).all()
                        or not 0 <= values["p_hat"] <= 1 or not 0 <= values["Q"] <= 1):
                    raise ValueError("invalid checkpoint risk prediction or visited status")
        decisions = [_read(arm / f"decision_{call}.json") for call in range(129, 193)]
        experiment.append({**item, "validation": result,
                           "recommendations": recommendations, "shadows": shadows,
                           "panel_size": len(geometry["panel"]), "decisions": decisions})
    calls = sum(item["validation"]["physical_completed_calls"] for item in experiment)
    if (completion["validation_completed_calls"] != calls
            or completion["validation_attempted_calls"] != calls
            or completion["total_attempted_calls"] != SEARCH_CALLS + calls):
        raise ValueError("physical accounting differs from complete validation-vector ledger")
    return experiment, completion


def _policy_risk_score(points, policy, benchmark):
    if not points:
        return {"designs": 0, "true_feasible": 0}
    designs = [tuple(point["design"]) for point in points]
    true_p = np.asarray([benchmark.violation_probability(point) for point in designs])
    true_q95 = np.asarray([benchmark.mean_response(point)[2] +
                           ndtri(.95) * benchmark.noise_scale(point) for point in designs])
    feasible, severe = true_p <= .05, true_p > .10
    predicted = np.asarray([point[policy]["p_hat"] for point in points])
    safety = np.asarray([point[policy]["Q"] for point in points])
    q95 = np.asarray([point[policy]["mean_q95"] for point in points])
    def classify(accepted):
        covered = int(np.count_nonzero(accepted & feasible))
        return {"accepted": int(accepted.sum()), "true_feasible_covered": covered,
                "true_feasible_coverage": covered / int(feasible.sum()) if feasible.any() else None,
                "false_accepted": int(np.count_nonzero(accepted & ~feasible)),
                "severe_false_accepted": int(np.count_nonzero(accepted & severe))}
    return {"designs": len(points), "true_feasible": int(feasible.sum()),
            "true_severely_unsafe": int(severe.sum()),
            "physical_probability_mae": float(np.mean(np.abs(predicted - true_p))),
            "conditional_q95_mae": float(np.mean(np.abs(q95 - true_q95))),
            "conditional_q95_bias": float(np.mean(q95 - true_q95)),
            "p_hat_at_most_005": classify(predicted <= .05),
            "posterior_Q_at_least_095": classify(safety >= .95)}


def _validation_score(result, benchmark, reference, front_hv):
    returned = [tuple(design) for design in result["accepted_designs"]]
    errors, points = [], []
    for point in result["points"]:
        design = tuple(point["design"])
        true_mean = np.asarray(benchmark.mean_response(design)[:2])
        error = np.asarray(point["mean_response"][:2]) - true_mean
        true_p = benchmark.violation_probability(design)
        if point["accepted"]:
            errors.append(error)
        points.append({**point, "true_violation_probability": true_p,
                       "true_feasible": true_p <= .05, "severely_infeasible": true_p > .10,
                       "objective_mean_error": error.tolist()})
    error_array = np.asarray(errors)
    return {"returned_count": len(returned),
            "returned_true_feasible_count": sum(benchmark.violation_probability(x) <= .05 for x in returned),
            "returned_true_infeasible_count": sum(benchmark.violation_probability(x) > .05 for x in returned),
            "returned_severely_infeasible_count": sum(benchmark.violation_probability(x) > .10 for x in returned),
            "actual_returned_true_feasible_hv_ratio": _hv(returned, benchmark, reference) / front_hv,
            "returned_objective_mean_mae": np.mean(np.abs(error_array), axis=0).tolist() if errors else None,
            "returned_objective_mean_rmse": np.sqrt(np.mean(error_array ** 2, axis=0)).tolist() if errors else None,
            "physical_validation_calls": result["physical_completed_calls"],
            "returned_designs": result["accepted_designs"], "design_results": points}


def analyze(output=OUTPUT):
    experiment, completion = _checked_experiment(output)
    # Analytic truth begins only after every arm's search and validation records pass.
    arms = []
    for item in experiment:
        problem, policy = item["problem"], item["policy"]
        benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
        reference = item["reference"]
        front_hv = _hv(benchmark.reference_designs(), benchmark, reference)
        checkpoint_scores = {str(checkpoint): _checkpoint_score(
            recommendation, recommendation["response_prefix"], benchmark, reference, front_hv)
            for checkpoint, recommendation in item["recommendations"].items()}
        risk_scores = {}
        for checkpoint, shadow in item["shadows"].items():
            panel = shadow["points"][-item["panel_size"]:]
            axis = shadow["points"][:-item["panel_size"]]
            risk_scores[str(checkpoint)] = {
                "fixed_panel": _policy_risk_score(panel, policy, benchmark),
                "fixed_panel_unvisited": _policy_risk_score([p for p in panel if not p["visited"]], policy, benchmark),
                "axis_unvisited": _policy_risk_score([p for p in axis if not p["visited"]], policy, benchmark)}
        calls = item["recommendation"]["response_prefix"]
        learning = calls[128:]
        decisions = item["decisions"]
        compute = {part: sum(decision["seconds"][part] for decision in decisions)
                   for part in ("fit", "candidate", "selection", "evaluation")}
        compute["total"] = sum(compute.values())
        arms.append({"problem": problem, "geometry_seed": item["geometry_seed"], "policy": policy,
                     "logical_search_calls": len(calls), "physical_learning_calls": len(learning),
                     "checkpoints": checkpoint_scores, "risk_checkpoints": risk_scores,
                     "actual_validation": _validation_score(item["validation"], benchmark, reference, front_hv),
                     "new_learning_calls": sum(decision["selected_type"] == "new" for decision in decisions),
                     "repeat_learning_calls": sum(decision["selected_type"] == "repeat" for decision in decisions),
                     "learning_queries_true_p_above_005": sum(benchmark.violation_probability(row["design"]) > .05 for row in learning),
                     "learning_queries_true_p_above_010": sum(benchmark.violation_probability(row["design"]) > .10 for row in learning),
                     "all_zero_kg_fallback_decisions": sum(d["acquisition"]["fallback_triggered"] for d in decisions),
                     "decision_compute_seconds": compute})
    pairs = []
    for problem in PROBLEMS:
        for seed in SEEDS:
            pair = {row["policy"]: row for row in arms
                    if (row["problem"], row["geometry_seed"]) == (problem, seed)}
            expected = {policy: row["checkpoints"]["192"][
                "recommended_expected_true_feasible_hv_ratio_after_validation"]
                for policy, row in pair.items()}
            actual = {policy: row["actual_validation"]["actual_returned_true_feasible_hv_ratio"]
                      for policy, row in pair.items()}
            pairs.append({"problem": problem, "geometry_seed": seed,
                          "recommended_expected_hv_ratio": expected,
                          "G1_minus_G0_recommended_expected_hv_ratio": expected["G1"] - expected["G0"],
                          "actual_returned_true_feasible_hv_ratio": actual,
                          "G1_minus_G0_actual_returned_hv_ratio": actual["G1"] - actual["G0"]})
    return {"physical_accounting": {
                "shared_initial_calls": 768, "learning_calls": 768,
                "search_completed_calls": SEARCH_CALLS,
                "validation_completed_calls": completion["validation_completed_calls"],
                "validation_attempted_calls": completion["validation_attempted_calls"],
                "failed_or_unresolved_calls": completion["failed_or_unresolved_calls"],
                "total_attempted_calls": completion["total_attempted_calls"]},
            "arms": arms, "paired_blocks": pairs,
            "primary_measure": "recommended expected true-feasible hypervolume after independent binomial validation",
            "validation_replications_per_design": N_VALIDATION, "validation_cutoff": CUTOFF,
            "family_error_scope": "one terminal set with at most eight designs in one search arm",
            "benchmark_scope": "controlled heteroscedastic Gaussian extensions of Tan's three discrete problems",
            "inference_scope": "six development blocks; two independent response trajectories per block; descriptive evidence",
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
                      "expected_hv_192": [pair["recommended_expected_hv_ratio"]
                                          for pair in result["paired_blocks"]]}))


if __name__ == "__main__":
    main()
