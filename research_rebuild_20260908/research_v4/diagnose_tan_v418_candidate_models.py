"""Prefix-model predictions for post hoc high-value v4.18 candidates.

The six-block response ledger is checked before any benchmark truth is read.
This diagnostic performs no simulation and does not alter saved trajectories.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .analyze_tan_v418_prospective import OUTPUT_ROOT, _hv, _preflight
from .diagnose_tan_v418_gaps import (CALLS, _candidate_state,
                                      _fit_terminal_predictions)
from .tan_stress_benchmarks import TanStressBenchmark


DIAGNOSTIC_NAME = "gap_candidate_model_diagnostic.json"


def _candidate_model_state(decision, rows, benchmark, reference, front_hv):
    visited = list(dict.fromkeys(tuple(row["design"]) for row in rows))
    reach = _candidate_state(decision, visited, benchmark, reference, front_hv)
    choices = {name: reach[name] for name in
               ("best_new_in_full_pool", "best_new_in_scored_sixteen")}
    pool = [tuple(point) for point in decision["candidate_pool"]]
    selected_index = decision["selected_pool_index"]
    indices = list(dict.fromkeys([
        *[choice["pool_index"] for choice in choices.values() if choice is not None],
        selected_index,
    ]))
    points = [pool[index] for index in indices]
    predicted_y, predicted_p, q, predicted_retention = _fit_terminal_predictions(
        rows, benchmark.domain, points)
    selected_position = indices.index(selected_index)
    selected_saved_p = decision["selected_predictive_violation_probability"]
    if not np.isclose(predicted_p[selected_position], selected_saved_p,
                      rtol=1e-7, atol=1e-8):
        raise ValueError("prefix refit does not reproduce saved selected risk prediction")

    comparison = []
    for position, index in enumerate(indices):
        if index == selected_index and all(
                choice is None or choice["pool_index"] != index
                for choice in choices.values()):
            continue
        point = pool[index]
        true_y = np.asarray(benchmark.mean_response(point)[:2], dtype=float)
        true_p = benchmark.violation_probability(point)
        comparison.append({
            "pool_index": index, "design": list(point),
            "best_in_full_pool": choices["best_new_in_full_pool"] is not None
            and choices["best_new_in_full_pool"]["pool_index"] == index,
            "best_in_scored_sixteen":
                choices["best_new_in_scored_sixteen"] is not None
                and choices["best_new_in_scored_sixteen"]["pool_index"] == index,
            "truth_known_immediate_expected_hv_ratio_increment":
                next(choice["truth_known_immediate_expected_hv_ratio_increment"]
                     for choice in choices.values()
                     if choice is not None and choice["pool_index"] == index),
            "true_mean_objectives": true_y.tolist(),
            "predicted_mean_objectives": predicted_y[position].tolist(),
            "predicted_minus_true_objectives":
                (predicted_y[position] - true_y).tolist(),
            "true_violation_probability": float(true_p),
            "predicted_violation_probability": float(predicted_p[position]),
            "predicted_minus_true_violation_probability":
                float(predicted_p[position] - true_p),
            "working_posterior_feasibility_probability_Q": float(q[position]),
            "working_Q_at_least_095": bool(q[position] >= .95),
            "working_posterior_512rep_feasible_retention":
                float(predicted_retention[position]),
        })
    return {
        "decision_call": decision["calls_before"] + 1,
        "responses_before": len(rows),
        "selected_design": decision["selected_design"],
        "selected_type": decision["selected_type"],
        "selected_saved_predictive_violation_probability": selected_saved_p,
        "selected_refit_predictive_violation_probability":
            float(predicted_p[selected_position]),
        "best_new_in_full_pool": choices["best_new_in_full_pool"],
        "best_new_in_scored_sixteen": choices["best_new_in_scored_sixteen"],
        "unique_best_new_candidate_predictions": comparison,
    }


def analyze(output_root=OUTPUT_ROOT):
    blocks = _preflight(output_root)
    results = []
    for block in blocks:
        if block["problem"] not in ("RZDT1", "RZDT2"):
            continue
        benchmark = TanStressBenchmark(block["problem"], "heteroscedastic_gaussian")
        reference = block["protocol"]["reference"]
        front_hv = _hv(benchmark.reference_designs(), benchmark, reference)
        states = {}
        for call in CALLS:
            rows = [*block["initial"], *[
                entry["response"] for entry in block["actions"][:call-129]
            ]]
            decision = block["actions"][call-129]["decision"]
            states[str(call)] = _candidate_model_state(
                decision, rows, benchmark, reference, front_hv)
        results.append({"problem": block["problem"],
                        "geometry_seed": block["geometry_seed"],
                        "candidate_states": states})
    return {"new_physical_calls": 0,
            "actual_independent_terminal_validation_calls": 0,
            "truth_opened_after_six_block_preflight": True,
            "truth_known_immediate_new_design_increment_is_not_KG": True,
            "blocks": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()
    result = analyze(args.output_root)
    target = args.json_output or Path(args.output_root) / DIAGNOSTIC_NAME
    with target.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"output": str(target), "blocks": len(result["blocks"]),
                      "new_physical_calls": 0}))


if __name__ == "__main__":
    main()
