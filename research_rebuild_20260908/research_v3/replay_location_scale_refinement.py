"""Increase numerical outer-cover budgets on previously observed responses.

No sampler is imported or called. The replay does not add trajectories,
independent performance observations, or a new sampling policy. Every refined
recommendation is saved before previously recorded evaluator truth is read.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import sys
import time

from .location_scale_reference import LocationScaleReferenceLearner
from .run_continuous_reference import _atomic_json, _event, _sha256, _exact_hypervolume


def replay(source, output, *, max_boxes=512, max_profile_evaluations=4096):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError("Replay output cannot be overwritten; select a new directory")
    if any(type(value) is not int or value < 1 for value in (max_boxes, max_profile_evaluations)):
        raise ValueError("Numerical work budgets must be positive integers")
    original_protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    parameters = dict(original_protocol["learner_parameters"])
    original_parameters = dict(parameters)
    parameters.update(max_boxes=max_boxes, max_profile_evaluations=max_profile_evaluations)
    budgets = tuple(original_protocol["nested_budgets"])
    # Require unchanged inference mathematics; this study changes only numerical work limits.
    for name in ("location_scale_reference.py", "certified_numeric.py"):
        if _sha256(Path(__file__).resolve().with_name(name)) != original_protocol["source_hashes"][name]:
            raise ValueError("Core or interval arithmetic differs from the source experiment")
    histories, frozen_sources = {}, {}
    with (source / "execution_events.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            if record["state"] == "inference_updated":
                histories.setdefault(record["run_id"], []).append(record)
            elif record["state"] == "recommendation_frozen":
                frozen_sources[(record["run_id"], record["budget"])] = record
    if not histories or any(tuple(item["iteration"] for item in records) != tuple(range(1, max(budgets) + 1))
                            for records in histories.values()):
        raise ValueError("Complete original observation prefixes are required")
    for run_id, records in histories.items():
        if len({record["key"] for record in records}) != len(records):
            raise ValueError("Source online designs are repeated")
        for budget in budgets:
            recorded = frozen_sources[(run_id, budget)]
            if _sha256(source / recorded["relative_path"]) != recorded["sha256"]:
                raise ValueError("An original recommendation does not match its saved hash")
    output.mkdir(parents=True, exist_ok=False)
    source_hashes = {}
    for name in ("replay_location_scale_refinement.py", "location_scale_reference.py", "certified_numeric.py",
                 "run_continuous_reference.py", "continuous_reference.py"):
        original = Path(__file__).resolve().with_name(name)
        snapshot = output / "source_snapshot" / name
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(original.read_bytes())
        source_hashes[name] = _sha256(snapshot)
    protocol = {"evidence_role": "numerical_refinement_of_existing_responses_not_independent_performance",
                "source_experiment": str(source), "source_protocol_sha256": _sha256(source / "protocol.json"),
                "source_event_file_sha256": _sha256(source / "execution_events.jsonl"),
                "source_parameters": original_parameters, "replay_parameters": parameters,
                "nested_budgets": budgets, "runs": len(histories),
                "reused_original_response_count": sum(len(items) for items in histories.values()),
                "new_online_trajectory_calls": 0, "new_independent_evaluation_calls": 0,
                "original_calls_are_not_recounted_as_new_calls": True,
                "truth_read_policy": "all replay recommendations frozen before source run_results is read",
                "replay_predictive_density": "must exactly equal original prepare prediction",
                "interpretation": "change numerical cover work only, preserve observations and sampling orders; improved lower bounds are not assumed",
                "source_hashes": source_hashes, "environment": {"python": sys.version, "platform": sys.platform}}
    _atomic_json(output / "protocol.json", protocol)
    started, snapshots, point_differences = time.monotonic(), {}, []
    replayed = 0
    context = {"operation": "initialization"}
    try:
        with (output / "execution_events.jsonl").open("w", encoding="utf-8") as handle:
            for run_id, records in histories.items():
                learner = LocationScaleReferenceLearner(**parameters)
                _atomic_json(output / "initial_states" / f"{run_id}.json", {"state": learner.state(), "recommendation": learner.recommend()})
                run_started = time.monotonic()
                for original in records:
                    iteration, key = original["iteration"], original["key"]
                    context = {"operation": "deterministic_replay", "run_id": run_id, "iteration": iteration, "key": key}
                    prediction = learner.prepare(key)
                    if prediction != original["prediction"]:
                        raise ArithmeticError("Replay changed the original pre-response predictive density")
                    _event(handle, {"state": "replay_prepared", **context, "pre_response_prediction": prediction,
                                    "new_trajectory_calls": 0})
                    raw = original["response"]
                    state = learner.observe_interval(key, F(raw["midpoint"]), F(raw["radius"]))
                    recommendation = learner.recommend()
                    differences = [F(new) - F(old) for new, old in zip(recommendation["lower_probabilities"], original["recommendation"]["lower_probabilities"])]
                    point_differences.extend(differences)
                    _event(handle, {"state": "inference_updated", "run_id": run_id, "iteration": iteration,
                                    "key": key, "prediction": prediction, "response": raw, "inference_state": state,
                                    "recommendation": recommendation, "original_recommendation": original["recommendation"],
                                    "probability_lower_bound_differences": [str(value) for value in differences],
                                    "execution_scope": "replay_only_zero_new_trajectories"})
                    replayed += 1
                    if iteration in budgets:
                        old = frozen_sources[(run_id, iteration)]
                        old_path = source / old["relative_path"]
                        original_copy = output / "original_recommendations" / f"{run_id}_n{iteration}.json"
                        original_copy.parent.mkdir(parents=True, exist_ok=True)
                        original_copy.write_bytes(old_path.read_bytes())
                        result = {"run_id": run_id, "budget": iteration, "terminal_state": state,
                                  "recommendation": recommendation, "original_recommendation": original["recommendation"],
                                  "original_recommendation_sha256": old["sha256"],
                                  "online_keys": [item["key"] for item in records[:iteration]],
                                  "probability_lower_bound_differences": [str(value) for value in differences],
                                  "replay_elapsed_seconds": time.monotonic() - run_started,
                                  "new_trajectory_calls": 0}
                        path = output / "recommendations" / f"{run_id}_n{iteration}.json"
                        _atomic_json(path, result)
                        result["recommendation_sha256"] = _sha256(path)
                        snapshots[(run_id, iteration)] = result
                        _event(handle, {"state": "recommendation_frozen", "run_id": run_id, "budget": iteration,
                                        "relative_path": str(path.relative_to(output)), "sha256": result["recommendation_sha256"]})
                print(run_id + " replay completed", flush=True)
            _event(handle, {"state": "all_replay_recommendations_frozen", "snapshots": len(snapshots),
                            "replayed_existing_responses": replayed, "new_trajectory_calls": 0})
            # The first read of original evaluator outputs occurs only after every replay freeze.
            context = {"operation": "post_freeze_original_truth_evaluation"}
            original_rows = json.loads((source / "run_results.json").read_text(encoding="utf-8"))
            rows = []
            objectives = tuple(tuple(F(value) for value in pair) for pair in parameters["objectives"])
            for original in original_rows:
                result = snapshots[(original["run_id"], original["budget"])]
                selected = result["recommendation"]["keys"]
                feasible = set(original["true_feasible_keys"])
                hv = _exact_hypervolume(objectives, tuple(key for key in selected if key in feasible))
                coarse_candidates = set(original["recommendation"]["candidate_keys"])
                refined_candidates = set(result["recommendation"]["candidate_keys"])
                differences = [F(value) for value in result["probability_lower_bound_differences"]]
                row = {"run_id": original["run_id"], "world_index": original["world_index"],
                       "seed": original["seed"], "policy": original["policy"], "budget": original["budget"],
                       "original_recommendation": original["recommendation"], "refined_recommendation": result["recommendation"],
                       "original_recommendation_sha256": result["original_recommendation_sha256"],
                       "refined_recommendation_sha256": result["recommendation_sha256"],
                       "original_candidate_count": len(coarse_candidates), "refined_candidate_count": len(refined_candidates),
                       "added_candidate_keys": sorted(refined_candidates - coarse_candidates),
                       "lost_candidate_keys": sorted(coarse_candidates - refined_candidates),
                       "original_abstention": original["abstention"], "refined_abstention": not selected,
                       "original_feasible_hypervolume": original["feasible_hypervolume"], "refined_feasible_hypervolume": float(hv),
                       "feasible_hypervolume_change": float(hv - F(original["feasible_hypervolume_exact"])),
                       "oracle_hypervolume_exact": original["oracle_hypervolume_exact"],
                       "refined_regret": float(F(original["oracle_hypervolume_exact"]) - hv),
                       "refined_unsafe_terminal": any(key not in feasible for key in selected),
                       "terminal_probability_lower_bound_differences": result["probability_lower_bound_differences"],
                       "minimum_terminal_probability_bound_change": float(min(differences)),
                       "maximum_terminal_probability_bound_change": float(max(differences)),
                       "mean_terminal_probability_bound_change": float(sum(differences) / len(differences)),
                       "original_box_count": original["terminal_state"]["outer_box_count"],
                       "refined_box_count": result["terminal_state"]["outer_box_count"],
                       "replay_elapsed_seconds": result["replay_elapsed_seconds"], "new_trajectory_calls": 0}
                rows.append(row)
            summary = {"evidence_role": protocol["evidence_role"], "runs": len(histories), "nested_terminal_rows": len(rows),
                       "replayed_existing_responses": replayed, "new_online_trajectory_calls": 0,
                       "new_independent_evaluation_calls": 0, "elapsed_seconds": time.monotonic() - started,
                       "original_abstention_count": sum(row["original_abstention"] for row in rows),
                       "refined_abstention_count": sum(row["refined_abstention"] for row in rows),
                       "refined_unsafe_terminal_count": sum(row["refined_unsafe_terminal"] for row in rows),
                       "rows_with_added_candidates": sum(bool(row["added_candidate_keys"]) for row in rows),
                       "rows_with_lost_candidates": sum(bool(row["lost_candidate_keys"]) for row in rows),
                       "rows_with_hypervolume_improvement": sum(row["feasible_hypervolume_change"] > 0 for row in rows),
                       "rows_with_hypervolume_decrease": sum(row["feasible_hypervolume_change"] < 0 for row in rows),
                       "point_time_probability_bound_improvements": sum(value > 0 for value in point_differences),
                       "point_time_probability_bound_decreases": sum(value < 0 for value in point_differences),
                       "minimum_point_time_probability_bound_change": float(min(point_differences)),
                       "maximum_point_time_probability_bound_change": float(max(point_differences)),
                       "protocol_sha256": _sha256(output / "protocol.json"), "source_hashes": source_hashes,
                       "interpretation": "paired deterministic reprocessing of the same observations; differences isolate these numerical work settings, not additional information or independent performance"}
            _atomic_json(output / "run_results.json", rows)
            _atomic_json(output / "summary.json", summary)
    except BaseException as error:
        _atomic_json(output / "failure.json", {"exception": type(error).__name__, **context,
                                              "replayed_existing_responses": replayed, "new_trajectory_calls": 0})
        raise
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--max-boxes", type=int, default=512)
    parser.add_argument("--max-profile-evaluations", type=int, default=4096)
    args = parser.parse_args()
    print(json.dumps(replay(args.source, args.output, max_boxes=args.max_boxes,
                            max_profile_evaluations=args.max_profile_evaluations), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
