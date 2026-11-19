"""Replay one public predictive mixture on saved responses, without simulation.

All new decisions are written before original evaluation results are read.
The continuous tested parameter domain and numerical effort remain unchanged.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import re
import sys
import time

import numpy as np

from .mixture_predictive_reference import MixturePredictiveReferenceLearner
from .run_continuous_reference import _atomic_json, _event, _sha256, _exact_hypervolume


def _read_sources(sources):
    datasets, seen, parameters = [], set(), None
    if not sources or len(set(sources)) != len(sources):
        raise ValueError("Provide distinct original response sources")
    for source in sources:
        protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
        if protocol["nested_budgets"] != [12, 24] or set(protocol["policies"]) != {"uniform_without_replacement", "known_precision_order"}:
            raise ValueError("This comparison requires the original two fixed orders and N12/N24")
        current = protocol["learner_parameters"]
        if parameters is not None and current != parameters:
            raise ValueError("Public problem and numerical work must agree across sources")
        parameters = current
        if current["max_boxes"] != 128 or current["max_profile_evaluations"] != 512:
            raise ValueError("The predeclared mixture comparison preserves 128 boxes and 512 profiles")
        for name in ("location_scale_reference.py", "certified_numeric.py"):
            if _sha256(Path(__file__).with_name(name)) != protocol["source_hashes"][name]:
                raise ValueError("Original continuous geometry or interval arithmetic changed")
        histories, frozen = {}, {}
        with (source / "execution_events.jsonl").open(encoding="utf-8") as handle:
            for line in handle:
                event = json.loads(line)
                if event["state"] == "inference_updated":
                    histories.setdefault(event["run_id"], []).append(event)
                elif event["state"] == "recommendation_frozen":
                    identity = (event["run_id"], event["budget"])
                    if identity in frozen:
                        raise ValueError("Duplicate original recommendation")
                    frozen[identity] = event
        if not histories:
            raise ValueError("Source has no observations")
        for run_id, records in histories.items():
            if run_id in seen or [item["iteration"] for item in records] != list(range(1, 25)) or len({item["key"] for item in records}) != 24:
                raise ValueError("Run identities and 24-response prefixes must be distinct and complete")
            seen.add(run_id)
            match = re.fullmatch(r"world(\d+)_(uniform_without_replacement|known_precision_order)_seed(\d+)", run_id)
            if match is None:
                raise ValueError("Source identity does not encode the declared fixed order")
            _, policy, seed_text = match.groups()
            if policy == "uniform_without_replacement":
                expected_order = tuple(int(key) for key in np.random.default_rng(np.random.SeedSequence([680217, int(seed_text)])).permutation(range(len(current["means"]))))
            else:
                expected_order = tuple(sorted(range(len(current["means"])), key=lambda key: (F(current["standard_deviations"][key])**2, key)))
            if tuple(item["key"] for item in records) != expected_order[:24]:
                raise ValueError("Recorded observations do not follow the predeclared fixed order")
            for item in records:
                raw = item["response"]
                midpoint, radius, response = F(raw["midpoint"]), F(raw["radius"]), F(raw["returned_response_exact"])
                if radius < 0 or abs(response - midpoint) > radius or F.from_float(float.fromhex(raw["returned_response_hex"])) != response:
                    raise ValueError("Saved interval does not enclose the recorded machine response")
                if item["prediction"]["key"] != item["key"]:
                    raise ValueError("Original pre-response prediction has a different key")
            for budget in (12, 24):
                event = frozen[(run_id, budget)]
                if _sha256(source / event["relative_path"]) != event["sha256"]:
                    raise ValueError("An original recommendation was changed")
        datasets.append((source, histories, frozen))
    return datasets, parameters, seen


def replay(sources, output, *, baseline=None):
    sources = tuple(Path(value).resolve() for value in sources)
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Use a new output directory; previous research results are preserved")
    datasets, parameters, seen = _read_sources(sources)
    specification = Path(__file__).resolve().parents[1] / "reviews" / "mixture_predictive_study_specification.md"
    if not specification.is_file():
        raise FileNotFoundError("The study specification must exist before the replay")
    output.mkdir(parents=True, exist_ok=False)
    hashes = {}
    for name in ("replay_mixture_predictive_reference.py", "mixture_predictive_reference.py", "location_scale_reference.py",
                 "certified_numeric.py", "run_continuous_reference.py", "continuous_reference.py"):
        snapshot = output / "source_snapshot" / name
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(Path(__file__).with_name(name).read_bytes())
        hashes[name] = _sha256(snapshot)
    (output / "study_specification.md").write_bytes(specification.read_bytes())
    initial = MixturePredictiveReferenceLearner(**parameters)
    protocol = {
        "evidence_role": "paired_public_predictive_mixture_replay_on_existing_development_responses",
        "learner_parameters": parameters, "nested_budgets": [12, 24], "runs": len(seen),
        "predictive_density": "one public 5 by 3 Gaussian mixture; exact rational normalized predictable weights",
        "tested_parameter_space": "the entire original continuous rectangle, not the 15 numerator nodes",
        "initial_state": initial.state(), "source_hashes": hashes,
        "study_specification_sha256": _sha256(specification),
        "sources": [{"path": str(source), "protocol_sha256": _sha256(source / "protocol.json"),
                     "events_sha256": _sha256(source / "execution_events.jsonl")} for source in sources],
        "baseline_path": str(Path(baseline).resolve()) if baseline is not None else None,
        "truth_read_policy": "all new recommendations written before original or fixed-order evaluation results are read",
        "risk_scope": "same continuous density-ratio time-uniform bound at delta=1/20; cutoff=3; conditional Gaussian observation model",
        "comparison_scope": "development comparison of one publicly specified numerator; no new independent performance replication",
        "replayed_existing_responses": sum(len(records) for _, histories, _ in datasets for records in histories.values()),
        "new_online_trajectory_calls": 0, "new_independent_evaluation_calls": 0,
        "environment": {"python": sys.version, "platform": sys.platform}}
    _atomic_json(output / "protocol.json", protocol)
    started, processed, snapshots = time.monotonic(), 0, {}
    context = {"operation": "initialization"}
    try:
        with (output / "execution_events.jsonl").open("w", encoding="utf-8") as handle:
            for source, histories, original_frozen in datasets:
                for run_id, records in histories.items():
                    model = MixturePredictiveReferenceLearner(**parameters)
                    _atomic_json(output / "initial_states" / f"{run_id}.json", {"state": model.state(), "recommendation": model.recommend()})
                    run_started = time.monotonic()
                    for original in records:
                        iteration, key = original["iteration"], original["key"]
                        context = {"operation": "mixture_response_replay", "run_id": run_id, "iteration": iteration, "key": key}
                        prediction = model.prepare(key)
                        _event(handle, {"state": "replay_prepared", **context, "pre_response_prediction": prediction, "new_trajectory_calls": 0})
                        raw = original["response"]
                        state = model.observe_interval(key, F(raw["midpoint"]), F(raw["radius"]))
                        recommendation = model.recommend()
                        processed += 1
                        _event(handle, {"state": "inference_updated", **context, "prediction": prediction, "response": raw,
                                        "inference_state": state, "recommendation": recommendation,
                                        "original_prediction": original["prediction"], "original_statistics": original["inference_state"]["statistics"],
                                        "new_trajectory_calls": 0})
                        if iteration in (12, 24):
                            old = original_frozen[(run_id, iteration)]
                            copy = output / "original_recommendations" / f"{run_id}_n{iteration}.json"
                            copy.parent.mkdir(parents=True, exist_ok=True)
                            copy.write_bytes((source / old["relative_path"]).read_bytes())
                            result = {"run_id": run_id, "budget": iteration, "terminal_state": state, "recommendation": recommendation,
                                      "source_experiment": str(source), "original_recommendation_sha256": old["sha256"],
                                      "online_keys": [item["key"] for item in records[:iteration]],
                                      "replay_elapsed_seconds": time.monotonic() - run_started, "new_trajectory_calls": 0}
                            path = output / "recommendations" / f"{run_id}_n{iteration}.json"
                            _atomic_json(path, result)
                            result["recommendation_sha256"] = _sha256(path)
                            snapshots[(run_id, iteration)] = result
                            _event(handle, {"state": "recommendation_frozen", "run_id": run_id, "budget": iteration,
                                            "relative_path": str(path.relative_to(output)), "sha256": result["recommendation_sha256"]})
                    print(run_id + " mixture replay completed", flush=True)
            _event(handle, {"state": "all_replay_recommendations_frozen", "snapshots": len(snapshots),
                            "replayed_existing_responses": processed, "new_trajectory_calls": 0})
            # Evaluator truth, prior performance, and traditional baseline are read only now.
            context = {"operation": "post_freeze_evaluation"}
            baseline_rows = {}
            if baseline is not None:
                baseline = Path(baseline).resolve()
                for row in json.loads((baseline / "run_results.json").read_text(encoding="utf-8")):
                    identity = (row["run_id"], row["budget"])
                    if identity in baseline_rows:
                        raise ValueError("Duplicate traditional baseline row")
                    baseline_rows[identity] = row
                if set(baseline_rows) != set(snapshots):
                    raise ValueError("The baseline must contain exactly the same paired observations")
                _event(handle, {"state": "baseline_evaluation_read", "path": str(baseline), "results_sha256": _sha256(baseline / "run_results.json")})
            rows = []
            objectives = tuple(tuple(F(value) for value in pair) for pair in parameters["objectives"])
            for source, _, _ in datasets:
                for old in json.loads((source / "run_results.json").read_text(encoding="utf-8")):
                    identity = (old["run_id"], old["budget"])
                    result = snapshots[identity]
                    rec, state = result["recommendation"], result["terminal_state"]
                    feasible = set(old["true_feasible_keys"])
                    hv = _exact_hypervolume(objectives, tuple(key for key in rec["keys"] if key in feasible))
                    oracle = F(old["oracle_hypervolume_exact"])
                    theta, variance = F(old["theta"]), F(old["variance_multiplier"])
                    contained = any(F(box["theta_bounds"][0]) <= theta <= F(box["theta_bounds"][1]) and
                                    F(box["variance_multiplier_bounds"][0]) <= variance <= F(box["variance_multiplier_bounds"][1]) for box in state["outer_boxes"])
                    p_error = max(float(F(bound)) - truth for bound, truth in zip(rec["lower_probabilities"], old["true_probabilities"]))
                    old_candidates, new_candidates = set(old["recommendation"]["candidate_keys"]), set(rec["candidate_keys"])
                    row = {**{name: old[name] for name in ("run_id", "world_index", "seed", "policy", "budget", "theta", "variance_multiplier", "oracle_hypervolume_exact", "all_oracle_portfolios")},
                           "original_recommendation": old["recommendation"], "mixture_recommendation": rec,
                           "original_recommendation_sha256": result["original_recommendation_sha256"], "mixture_recommendation_sha256": result["recommendation_sha256"],
                           "original_abstention": old["abstention"], "mixture_abstention": not rec["keys"],
                           "original_unsafe_terminal": old["unsafe_terminal"], "mixture_unsafe_terminal": any(key not in feasible for key in rec["keys"]),
                           "mixture_outer_cover_excludes_truth": not contained, "mixture_probability_bound_failure_with_1e_12_tolerance": p_error > 1e-12,
                           "mixture_maximum_probability_lower_minus_truth": p_error,
                           "original_candidate_count": len(old_candidates), "mixture_candidate_count": len(new_candidates),
                           "added_candidate_keys": sorted(new_candidates - old_candidates), "lost_candidate_keys": sorted(old_candidates - new_candidates),
                           "original_feasible_hypervolume_exact": old["feasible_hypervolume_exact"], "mixture_feasible_hypervolume_exact": str(hv),
                           "hypervolume_change_exact": str(hv - F(old["feasible_hypervolume_exact"])),
                           "original_relative_hypervolume": old["relative_hypervolume"], "mixture_relative_hypervolume": float(hv / oracle) if oracle else None,
                           "mixture_regret": float(oracle - hv), "mixture_replay_elapsed_seconds": result["replay_elapsed_seconds"],
                           "mixture_total_profile_evaluations": state["total_profile_evaluations"], "new_trajectory_calls": 0}
                    if baseline_rows:
                        base = baseline_rows[identity]
                        if base["original_recommendation_sha256"] != result["original_recommendation_sha256"]:
                            raise ValueError("Traditional baseline uses a different original recommendation")
                        row.update({key: base[key] for key in ("baseline_recommendation", "baseline_abstention", "baseline_relative_hypervolume", "baseline_unsafe_terminal", "baseline_feasible_hypervolume_exact")})
                    rows.append(row)
            aggregates = []
            for policy in ("uniform_without_replacement", "known_precision_order"):
                for budget in (12, 24):
                    selected = [row for row in rows if row["policy"] == policy and row["budget"] == budget]
                    aggregate = {"policy": policy, "budget": budget, "rows": len(selected)}
                    for name in ("original_abstention", "mixture_abstention", "mixture_unsafe_terminal", "mixture_outer_cover_excludes_truth", "mixture_probability_bound_failure_with_1e_12_tolerance"):
                        aggregate[name] = sum(row[name] for row in selected)
                    for name in ("original_candidate_count", "mixture_candidate_count", "original_relative_hypervolume", "mixture_relative_hypervolume", "mixture_regret"):
                        aggregate["mean_" + name] = sum(row[name] for row in selected) / len(selected)
                    if baseline_rows:
                        aggregate["baseline_abstention"] = sum(row["baseline_abstention"] for row in selected)
                        aggregate["mean_baseline_relative_hypervolume"] = sum(row["baseline_relative_hypervolume"] for row in selected) / len(selected)
                    aggregates.append(aggregate)
            summary = {"evidence_role": protocol["evidence_role"], "runs": len(seen), "nested_terminal_rows": len(rows),
                       "replayed_existing_responses": processed, "new_online_trajectory_calls": 0, "new_independent_evaluation_calls": 0,
                       "elapsed_seconds": time.monotonic() - started, "aggregates": aggregates,
                       "original_abstention_count": sum(row["original_abstention"] for row in rows), "mixture_abstention_count": sum(row["mixture_abstention"] for row in rows),
                       "mixture_unsafe_terminal_count": sum(row["mixture_unsafe_terminal"] for row in rows),
                       "rows_with_hypervolume_improvement": sum(F(row["hypervolume_change_exact"]) > 0 for row in rows),
                       "rows_with_hypervolume_decrease": sum(F(row["hypervolume_change_exact"]) < 0 for row in rows),
                       "rows_with_added_candidates": sum(bool(row["added_candidate_keys"]) for row in rows),
                       "rows_with_lost_candidates": sum(bool(row["lost_candidate_keys"]) for row in rows),
                       "protocol_sha256": _sha256(output / "protocol.json"), "source_hashes": hashes,
                       "interpretation": "same-observation development comparison, same time-uniform guarantee for two predictive densities; traditional baseline protects only two fixed looks"}
            _atomic_json(output / "run_results.json", rows)
            _atomic_json(output / "summary.json", summary)
    except BaseException as error:
        _atomic_json(output / "failure.json", {"exception": type(error).__name__, **context, "replayed_existing_responses": processed, "new_trajectory_calls": 0})
        raise
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.sources, args.output, baseline=args.baseline), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
