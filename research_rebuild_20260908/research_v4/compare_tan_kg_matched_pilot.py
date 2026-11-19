"""Read-only, post-run comparison of two matched Tan sequential-KG pilots.

Run only after both executors have exited and saved their 168-call summaries.
Evaluator truth is used here for diagnosis, never for either learner.
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from .tan_benchmarks import TanBenchmark
from .terminal import hypervolume_2d


def _read_completed(output):
    summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    if summary["completed"] < 168:
        raise ValueError(f"{output}: wait for at least 128+40 completed calls")
    protocol = json.loads((output / "protocol.json").read_text(encoding="utf-8"))
    with (output / "events.jsonl").open(encoding="utf-8") as stream:
        events = [json.loads(line) for line in stream]
    rows = {
        "responses": [row for row in events if row["event"] == "responses" and row["completed"] <= 168],
        "action_scores": [row for row in events if row["event"] == "action_scores" and row["calls"] < 168],
        "model": [row for row in events if row["event"] == "model" and row["calls"] <= 168],
        "candidate": [row for row in events if row["event"] == "candidate" and row["calls"] < 168],
    }
    responses = rows["responses"]
    if (len(responses) != 168 or len(rows["action_scores"]) != 40
            or len(rows["model"]) != 41 or len(rows["candidate"]) != 40
            or [row["completed"] for row in responses] != list(range(1, 169))
            or any(row["phase"] != "initialization" for row in responses[:128])
            or any(row["phase"] != "learning" for row in responses[128:])):
        raise ValueError(f"{output}: first 168 events are not the completed 128+40 pilot")
    if summary["completed"] == 168:
        wall, source = summary["wall_seconds"], "current_168_call_summary"
    elif (output / "pause_168_summary.json").exists():
        prior = json.loads((output / "pause_168_summary.json").read_text(encoding="utf-8"))
        if prior["completed"] != 168:
            raise ValueError(f"{output}: saved pause summary does not describe call 168")
        wall, source = prior["wall_seconds"], "captured_prior_summary_before_continuation"
    else:
        wall, source = None, "unavailable_after_continuation"
    return {"wall_seconds": wall, "wall_seconds_source": source}, protocol, rows


def _truth_trajectory(protocol, responses):
    benchmark = TanBenchmark(protocol["metadata"]["problem"])
    reference = protocol["reference"]
    alpha = protocol["alpha"]
    front = benchmark.reference_designs()
    optimum = hypervolume_2d([benchmark.mean_response(p)[:2] for p in front], reference)
    seen = set()

    def ratio():
        safe_points = [benchmark.mean_response(p)[:2] for p in seen
                       if benchmark.violation_probability(p) <= alpha]
        return hypervolume_2d(safe_points, reference) / optimum

    for row in responses[:128]:
        seen.add(tuple(row["design"]))
    trajectory = [ratio()]
    for row in responses[128:]:
        seen.add(tuple(row["design"]))
        trajectory.append(ratio())
    safe_inside = [p for p in seen if benchmark.violation_probability(p) <= alpha
                   and all(f < r for f, r in zip(benchmark.mean_response(p)[:2], reference))]
    return {
        "archive_hv_ratio_by_learning_call_0_to_40": trajectory,
        "first_positive_hv_learning_call": next((i for i, value in enumerate(trajectory) if value > 0), None),
        "unique_safe_designs_inside_reference": len(safe_inside),
        "exact_front_designs_evaluated": len(seen.intersection(front)),
        "full_front_hv": optimum,
    }


def _summarize(summary, protocol, rows):
    scores = rows["action_scores"]
    models = rows["model"]
    selection = sum(row["selection_seconds"] for row in scores)
    evaluation = sum(row["evaluation_seconds"] for row in scores)
    prediction = sum(row["pool_prediction_seconds"] for row in scores)
    update = sum(row["model_update_seconds"] for row in models)
    return {
        "wall_seconds": summary["wall_seconds"],
        "wall_seconds_source": summary["wall_seconds_source"],
        "learning_action_counts": dict(Counter(row["selected_type"] for row in scores)),
        "fallback_calls": sum(row["fallback_triggered"] for row in scores),
        "acquisition_counts": dict(Counter(row["acquisition"] for row in scores)),
        "unique_learning_designs": len({tuple(row["design"]) for row in rows["responses"]}),
        "selection_seconds_sum": selection,
        "independent_evaluation_seconds_sum": evaluation,
        "pool_prediction_seconds_sum": prediction,
        "model_update_seconds_sum": update,
        "model_updates": len(models),
        "objective_full_refits": sum(row["objective_full_refit"] for row in models),
        "risk_amplitude_reselections": sum(row["risk_amplitude_reselected"] for row in models),
        "posterior_terminal_solves": sum(row["posterior_terminal_solves"] for row in scores),
        "true_archive": _truth_trajectory(protocol, rows["responses"]),
    }


def compare(baseline_output, candidate_output):
    base_summary, base_protocol, base = _read_completed(Path(baseline_output))
    new_summary, new_protocol, new = _read_completed(Path(candidate_output))
    base_config = {key: value for key, value in base_protocol["config"].items()
                   if key != "kg_numeric_rule"}
    new_config = {key: value for key, value in new_protocol["config"].items()
                  if key != "kg_numeric_rule"}
    controls_match = (base_config == new_config
                      and all(base_protocol[key] == new_protocol[key]
                              for key in ("seed", "reference", "domain_levels", "alpha", "metadata")))
    base_responses, new_responses = base["responses"], new["responses"]
    initial_match = base_responses[:128] == new_responses[:128]
    old_actions, new_actions = base["action_scores"], new["action_scores"]
    pair_match = [a["selected_type"] == b["selected_type"]
                  and a["selected_design"] == b["selected_design"]
                  for a, b in zip(old_actions, new_actions)]
    first_divergence = next((i + 1 for i, equal in enumerate(pair_match) if not equal), None)
    shortlists_match = all([row["action_index"] for row in a["actions"]]
                           == [row["action_index"] for row in b["actions"]]
                           for a, b in zip(old_actions, new_actions))
    score_fields = ("kg", "kg_standard_error", "paired_gain", "paired_gain_standard_error",
                    "paired_gain_conditional_outer_mcse")
    max_score_differences = {
        key: max(abs(x[key] - y[key]) for a, b in zip(old_actions, new_actions)
                 for x, y in zip(a["actions"], b["actions"]))
        for key in score_fields
    } if shortlists_match else None
    return {
        "numeric_rules": [base_protocol["config"].get("kg_numeric_rule", "legacy"),
                          new_protocol["config"].get("kg_numeric_rule", "legacy")],
        "matched_controls_excluding_numeric_rule": controls_match,
        "initial_128_responses_exactly_equal": initial_match,
        "first_action_divergence_learning_call": first_divergence,
        "first_divergence_actions": None if first_divergence is None else {
            "baseline": {key: old_actions[first_divergence - 1][key]
                         for key in ("selected_type", "selected_design", "acquisition")},
            "candidate": {key: new_actions[first_divergence - 1][key]
                          for key in ("selected_type", "selected_design", "acquisition")},
        },
        "matching_learning_actions_out_of_40": sum(pair_match),
        "same_16_action_shortlist_each_learning_call": shortlists_match,
        "action_score_rows_differ": sum(a["actions"] != b["actions"]
                                        for a, b in zip(old_actions, new_actions)),
        "ranking_rows_differ": sum(a["rankings"] != b["rankings"]
                                   for a, b in zip(old_actions, new_actions)),
        "max_absolute_action_score_differences": max_score_differences,
        "matching_learning_responses_before_first_divergence":
            sum(a == b for a, b in zip(base_responses[128:128 + (first_divergence or 41) - 1],
                                       new_responses[128:128 + (first_divergence or 41) - 1])),
        "baseline": _summarize(base_summary, base_protocol, base),
        "candidate": _summarize(new_summary, new_protocol, new),
        "interpretation": "True hypervolume is post hoc archive diagnosis, not independent terminal validation."
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline_output", type=Path)
    parser.add_argument("candidate_output", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.baseline_output, args.candidate_output), indent=2))


if __name__ == "__main__":
    main()
