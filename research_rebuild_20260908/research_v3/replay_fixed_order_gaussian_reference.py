"""Compare fixed-order Gaussian inference on frozen existing responses only."""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import sys
import time

from .fixed_order_gaussian_reference import FixedOrderGaussianReference, verified_critical_values
from .run_continuous_reference import _atomic_json, _event, _sha256, _exact_hypervolume


def replay(sources, output):
    sources, output = tuple(Path(value).resolve() for value in sources), Path(output).resolve()
    if output.exists():
        raise FileExistsError("Use a new directory; the fixed-order replay does not overwrite results")
    if not sources or len(set(sources)) != len(sources):
        raise ValueError("Provide distinct frozen source experiments")
    critical = {str(degrees): dict(verified_critical_values(degrees)) for degrees in (11, 23)}
    datasets, seen_runs, common_parameters = [], set(), None
    argument_names = ("means", "standard_deviations", "objectives", "theta_bounds", "variance_multiplier_bounds", "threshold", "alpha", "capacity")
    for source in sources:
        protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
        if protocol["nested_budgets"] != [12, 24] or set(protocol["policies"]) != {"uniform_without_replacement", "known_precision_order"}:
            raise ValueError("The baseline is limited to the two predeclared fixed-order policies and N12/N24")
        parameters = {key: protocol["learner_parameters"][key] for key in argument_names}
        if common_parameters is not None and parameters != common_parameters:
            raise ValueError("All sources must use the same public Gaussian problem")
        common_parameters = parameters
        if _sha256(Path(__file__).resolve().with_name("certified_numeric.py")) != protocol["source_hashes"]["certified_numeric.py"]:
            raise ValueError("Interval arithmetic changed since the source experiments")
        histories, frozen = {}, {}
        with (source / "execution_events.jsonl").open(encoding="utf-8") as handle:
            for line in handle:
                event = json.loads(line)
                if event["state"] == "inference_updated":
                    histories.setdefault(event["run_id"], []).append({key: event[key] for key in ("iteration", "key", "response")})
                elif event["state"] == "recommendation_frozen":
                    frozen[(event["run_id"], event["budget"])] = event
        for run_id, records in histories.items():
            if run_id in seen_runs or [item["iteration"] for item in records] != list(range(1, 25)) or len({item["key"] for item in records}) != 24:
                raise ValueError("Every source run must have a unique identity and a complete distinct 24-response prefix")
            seen_runs.add(run_id)
            for budget in (12, 24):
                record = frozen[(run_id, budget)]
                if _sha256(source / record["relative_path"]) != record["sha256"]:
                    raise ValueError("An original frozen recommendation was changed")
        datasets.append((source, protocol, histories, frozen))
    output.mkdir(parents=True, exist_ok=False)
    source_hashes = {}
    for name in ("replay_fixed_order_gaussian_reference.py", "fixed_order_gaussian_reference.py", "certified_numeric.py",
                 "location_scale_reference.py", "run_continuous_reference.py", "continuous_reference.py"):
        snapshot = output / "source_snapshot" / name
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(Path(__file__).resolve().with_name(name).read_bytes())
        source_hashes[name] = _sha256(snapshot)
    protocol = {"evidence_role": "fixed_order_two_look_baseline_on_existing_responses", "public_parameters": common_parameters,
                "sources": [{"path": str(source), "protocol_sha256": _sha256(source / "protocol.json"),
                             "events_sha256": _sha256(source / "execution_events.jsonl")} for source in sources],
                "source_hashes": source_hashes, "critical_value_checks": critical,
                "fixed_budgets": [12, 24], "one_sided_error_per_parameter_per_look": "1/80",
                "simultaneous_error_bound_per_run_over_both_looks": "1/20",
                "scope": "correct Gaussian common location and variance multiplier, known relative scales, response-independent sampling order",
                "not_claimed": "arbitrary stopping, response-adaptive designs, or joint 95 percent coverage over methods/seeds/worlds",
                "observation_intervals": "raw-response radii correct the weighted mean and residual sum of squares upward",
                "truth_read_policy": "freeze all new recommendations before reading original evaluator outputs",
                "replayed_existing_responses": sum(len(records) for _, _, histories, _ in datasets for records in histories.values()),
                "new_online_trajectory_calls": 0, "new_independent_evaluation_calls": 0,
                "environment": {"python": sys.version, "platform": sys.platform}}
    _atomic_json(output / "protocol.json", protocol)
    started, snapshots, processed = time.monotonic(), {}, 0
    context = {"operation": "initialization"}
    try:
        with (output / "execution_events.jsonl").open("w", encoding="utf-8") as handle:
            for source, _, histories, original_frozen in datasets:
                for run_id, records in histories.items():
                    model = FixedOrderGaussianReference(**common_parameters, sampling_order=tuple(item["key"] for item in records))
                    _event(handle, {"state": "fixed_order_declared", "run_id": run_id,
                                    "sampling_order": list(model.sampling_order), "critical_values": critical, "new_trajectory_calls": 0})
                    run_started = time.monotonic()
                    for original in records:
                        iteration, key, raw = original["iteration"], original["key"], original["response"]
                        context = {"operation": "fixed_order_replay", "run_id": run_id, "iteration": iteration, "key": key}
                        state = model.observe_interval(key, F(raw["midpoint"]), F(raw["radius"]))
                        processed += 1
                        _event(handle, {"state": "fixed_order_replay_updated", **context, "response": raw,
                                        "inference_state": state, "new_trajectory_calls": 0})
                        if iteration in (12, 24):
                            original_event = original_frozen[(run_id, iteration)]
                            original_copy = output / "original_recommendations" / f"{run_id}_n{iteration}.json"
                            original_copy.parent.mkdir(parents=True, exist_ok=True)
                            original_copy.write_bytes((source / original_event["relative_path"]).read_bytes())
                            result = {"run_id": run_id, "budget": iteration, "terminal_state": state,
                                      "recommendation": model.recommend(), "source_experiment": str(source),
                                      "original_recommendation_sha256": original_event["sha256"],
                                      "online_keys": list(model.sampling_order[:iteration]),
                                      "replay_elapsed_seconds": time.monotonic() - run_started, "new_trajectory_calls": 0}
                            path = output / "recommendations" / f"{run_id}_n{iteration}.json"
                            _atomic_json(path, result)
                            result["recommendation_sha256"] = _sha256(path)
                            snapshots[(run_id, iteration)] = result
                            _event(handle, {"state": "recommendation_frozen", "run_id": run_id, "budget": iteration,
                                            "relative_path": str(path.relative_to(output)), "sha256": result["recommendation_sha256"]})
                    print(run_id + " fixed-order replay completed", flush=True)
            _event(handle, {"state": "all_replay_recommendations_frozen", "snapshots": len(snapshots),
                            "replayed_existing_responses": processed, "new_trajectory_calls": 0})
            # No original truth or derived performance result has been read before this line.
            context = {"operation": "post_freeze_truth_evaluation"}
            rows = []
            objectives = tuple(tuple(F(value) for value in pair) for pair in common_parameters["objectives"])
            for source, _, _, _ in datasets:
                original_rows = json.loads((source / "run_results.json").read_text(encoding="utf-8"))
                for original in original_rows:
                    result = snapshots[(original["run_id"], original["budget"])]
                    selected = result["recommendation"]["keys"]
                    feasible = set(original["true_feasible_keys"])
                    hv = _exact_hypervolume(objectives, tuple(key for key in selected if key in feasible))
                    oracle = F(original["oracle_hypervolume_exact"])
                    rectangle = result["terminal_state"]["outer_rectangle"]
                    theta, variance = F(original["theta"]), F(original["variance_multiplier"])
                    contained = rectangle is not None and F(rectangle["theta_bounds"][0]) <= theta <= F(rectangle["theta_bounds"][1]) and F(rectangle["variance_multiplier_bounds"][0]) <= variance <= F(rectangle["variance_multiplier_bounds"][1])
                    p_failure = max(float(F(bound)) - probability for bound, probability in zip(result["recommendation"]["lower_probabilities"], original["true_probabilities"]))
                    rows.append({"run_id": original["run_id"], "world_index": original["world_index"], "policy": original["policy"],
                        "seed": original["seed"], "budget": original["budget"], "theta": str(theta), "variance_multiplier": str(variance),
                        "original_recommendation": original["recommendation"], "baseline_recommendation": result["recommendation"],
                        "baseline_terminal_state": result["terminal_state"], "baseline_recommendation_sha256": result["recommendation_sha256"],
                        "original_recommendation_sha256": result["original_recommendation_sha256"],
                        "original_candidate_count": len(original["recommendation"]["candidate_keys"]),
                        "baseline_candidate_count": len(result["recommendation"]["candidate_keys"]),
                        "original_abstention": original["abstention"], "baseline_abstention": not selected,
                        "original_unsafe_terminal": original["unsafe_terminal"], "baseline_unsafe_terminal": any(key not in feasible for key in selected),
                        "baseline_parameter_rectangle_excludes_truth": not contained,
                        "baseline_probability_bound_failure_with_1e_12_tolerance": p_failure > 1e-12,
                        "baseline_maximum_probability_lower_minus_truth": p_failure,
                        "original_feasible_hypervolume": original["feasible_hypervolume"], "baseline_feasible_hypervolume": float(hv),
                        "baseline_feasible_hypervolume_exact": str(hv), "baseline_regret": float(oracle - hv),
                        "baseline_relative_hypervolume": float(hv / oracle) if oracle else None,
                        "original_regret": original["regret"], "original_relative_hypervolume": original["relative_hypervolume"],
                        "oracle_hypervolume_exact": str(oracle), "all_oracle_portfolios": original["all_oracle_portfolios"],
                        "baseline_replay_elapsed_seconds": result["replay_elapsed_seconds"], "new_trajectory_calls": 0})
            aggregates = []
            for policy in ("uniform_without_replacement", "known_precision_order"):
                for budget in (12, 24):
                    selected = [row for row in rows if row["policy"] == policy and row["budget"] == budget]
                    n = len(selected)
                    aggregates.append({"policy": policy, "budget": budget, "rows": n,
                        **{name: sum(row[name] for row in selected) for name in ("original_abstention", "baseline_abstention", "original_unsafe_terminal", "baseline_unsafe_terminal", "baseline_parameter_rectangle_excludes_truth", "baseline_probability_bound_failure_with_1e_12_tolerance")},
                        **{"mean_" + name: sum(row[name] for row in selected) / n for name in ("original_candidate_count", "baseline_candidate_count", "original_feasible_hypervolume", "baseline_feasible_hypervolume", "original_regret", "baseline_regret", "original_relative_hypervolume", "baseline_relative_hypervolume")}})
            summary = {"evidence_role": protocol["evidence_role"], "runs": len(seen_runs), "nested_terminal_rows": len(rows),
                       "replayed_existing_responses": processed, "new_online_trajectory_calls": 0, "new_independent_evaluation_calls": 0,
                       "elapsed_seconds": time.monotonic() - started, "aggregates": aggregates,
                       "original_abstention_count": sum(row["original_abstention"] for row in rows),
                       "baseline_abstention_count": sum(row["baseline_abstention"] for row in rows),
                       "baseline_unsafe_terminal_count": sum(row["baseline_unsafe_terminal"] for row in rows),
                       "runs_with_parameter_rectangle_exclusion_at_either_fixed_look": len({row["run_id"] for row in rows if row["baseline_parameter_rectangle_excludes_truth"]}),
                       "protocol_sha256": _sha256(output / "protocol.json"), "source_hashes": source_hashes,
                       "interpretation": "paired same-observation comparison; fixed-order two-look guarantee is narrower than the arbitrary-time adaptive-design density-ratio construction"}
            _atomic_json(output / "run_results.json", rows)
            _atomic_json(output / "summary.json", summary)
    except BaseException as error:
        _atomic_json(output / "failure.json", {"exception": type(error).__name__, **context,
                                              "replayed_existing_responses": processed, "new_trajectory_calls": 0})
        raise
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(replay(args.sources, args.output), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
