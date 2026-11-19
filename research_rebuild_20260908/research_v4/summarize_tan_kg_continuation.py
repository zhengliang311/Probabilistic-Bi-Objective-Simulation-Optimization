"""Read-only post-run summary of the 129-step Tan sequential-KG continuation."""

import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import median

from .compare_tan_kg_matched_pilot import _truth_trajectory
from .tan_benchmarks import TanBenchmark


def _window(actions):
    return {
        "learning_steps": [actions[0]["calls"] - 127, actions[-1]["calls"] - 127],
        "new": sum(row["selected_type"] == "new" for row in actions),
        "repeat": sum(row["selected_type"] == "repeat" for row in actions),
        "fallback": sum(row["fallback_triggered"] for row in actions),
        "median_selection_seconds": median(row["selection_seconds"] for row in actions),
        "median_independent_evaluation_seconds": median(row["evaluation_seconds"] for row in actions),
        "sum_selection_seconds": sum(row["selection_seconds"] for row in actions),
        "sum_independent_evaluation_seconds": sum(row["evaluation_seconds"] for row in actions),
    }


def summarize(output):
    output = Path(output)
    summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    if (summary["status"] != "paused_learning" or summary["attempted"] != 257
            or summary["completed"] != 257
            or summary["phase_attempted"] != {"initialization": 128, "learning": 129}
            or summary["validation_calls"] != 0):
        raise ValueError("wait for the completed 128+129 learning run")
    protocol = json.loads((output / "protocol.json").read_text(encoding="utf-8"))
    with (output / "events.jsonl").open(encoding="utf-8") as stream:
        events = [json.loads(line) for line in stream]
    responses = [row for row in events if row["event"] == "responses"]
    actions = [row for row in events if row["event"] == "action_scores"]
    models = [row for row in events if row["event"] == "model"]
    if (len(responses) != 257 or len(actions) != 129 or len(models) != 130
            or [row["completed"] for row in responses] != list(range(1, 258))
            or [row["calls"] for row in actions] != list(range(128, 257))
            or [row["calls"] for row in models] != list(range(128, 258))):
        raise ValueError("events disagree with the completed response sequence")
    refits = [row["calls"] for row in models if row["objective_full_refit"]]
    truth = _truth_trajectory(protocol, responses)
    curve = truth["archive_hv_ratio_by_learning_call_0_to_40"]
    benchmark = TanBenchmark(protocol["metadata"]["problem"])
    post = actions[-1]
    design = tuple(post["selected_design"])
    mean = benchmark.mean_response(design)
    return {
        "physical_calls": summary["completed"],
        "initialization_responses": 128,
        "learning_responses": 129,
        "validation_responses": 0,
        "objective_full_refit_at_total_calls": refits,
        "learning_128_model_refit": 256 in refits,
        "post_refit_action_uses_model_at_total_calls": post["calls"],
        "risk_amplitude_reselections": sum(row["risk_amplitude_reselected"] for row in models),
        "model_update_seconds_sum": sum(row["model_update_seconds"] for row in models),
        "learning_action_counts": dict(Counter(row["selected_type"] for row in actions)),
        "fallback_calls": sum(row["fallback_triggered"] for row in actions),
        "acquisition_counts": dict(Counter(row["acquisition"] for row in actions)),
        "first_16_actions": _window(actions[:16]),
        "last_16_actions": _window(actions[-16:]),
        "archive_hv_ratio_at_learning_calls": {str(i): curve[i] for i in (0, 40, 80, 128, 129)},
        "post_refit_action": {
            "design": design, "type": post["selected_type"],
            "acquisition": post["acquisition"], "fallback": post["fallback_triggered"],
            "selection_seconds": post["selection_seconds"],
            "independent_evaluation_seconds": post["evaluation_seconds"],
            "true_mean_objectives": mean[:2],
            "true_violation_probability": benchmark.violation_probability(design),
            "true_archive_hv_ratio_change": curve[129] - curve[128],
        },
        "wall_seconds_cumulative": summary["wall_seconds"],
        "interpretation": "Evaluator truth is post hoc archive diagnosis; terminal validation has not occurred."
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.output), indent=2))


if __name__ == "__main__":
    main()
