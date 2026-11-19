"""Predeclared small Gaussian location--scale development experiment.

Four fixed parameter worlds, two public sampling orders, paired seeds and
nested budgets. Only raw online trajectories are generated. Analytic truth is
read after all recommendations for a run have been saved; it is never sampled
or supplied to the learner. This is a mechanism study, not external validation.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from fractions import Fraction as F
import json
from pathlib import Path
import sys
import time

import numpy as np
import scipy

from .location_scale_reference import LocationScaleReferenceLearner
from .location_scale_problem import make_location_scale_problem, RawLocationScaleSampler, LocationScaleEvaluator
from .run_continuous_reference import _atomic_json, _event, _quantize, _sha256, _exact_hypervolume


def _contains(state, theta, variance):
    return any(F(box["theta_bounds"][0]) <= theta <= F(box["theta_bounds"][1])
               and F(box["variance_multiplier_bounds"][0]) <= variance <= F(box["variance_multiplier_bounds"][1])
               for box in state["outer_boxes"])


def run(output, *, seeds=4, seed_start=0, budgets=(12, 24), max_boxes=128, max_profile_evaluations=512):
    output = Path(output).resolve()
    budgets = tuple(budgets)
    if output.exists():
        raise FileExistsError("Choose a new output directory; existing experiments cannot be overwritten or replayed")
    if type(seeds) is not int or seeds < 1 or not budgets or tuple(sorted(set(budgets))) != budgets:
        raise ValueError("Require positive seeds and increasing unique budgets")
    if type(seed_start) is not int or seed_start < 0 or seed_start + seeds > 10000:
        raise ValueError("Seed indices must remain in [0,9999] to keep world streams distinct")
    if any(type(value) is not int or value < 1 for value in (max_boxes, max_profile_evaluations)):
        raise ValueError("Box and profile budgets must be positive integers")
    problem = make_location_scale_problem()
    if any(type(n) is not int or not 1 <= n <= len(problem.keys) for n in budgets):
        raise ValueError("Budgets must be positive integers within the unique-design capacity")
    parameters = dict(means=problem.means, standard_deviations=problem.standard_deviations,
                      objectives=problem.objectives, theta_bounds=problem.theta_bounds,
                      variance_multiplier_bounds=problem.variance_multiplier_bounds,
                      threshold=problem.threshold, alpha=problem.alpha, capacity=problem.capacity,
                      max_boxes=max_boxes, max_profile_evaluations=max_profile_evaluations)
    resolution = F(1, 2**30)
    output.mkdir(parents=True, exist_ok=False)
    source_hashes = {}
    for name in ("run_location_scale_reference.py", "location_scale_reference.py", "location_scale_problem.py",
                 "certified_numeric.py", "run_continuous_reference.py", "continuous_reference.py"):
        source = Path(__file__).resolve().with_name(name)
        destination = output / "source_snapshot" / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source.read_bytes())
        source_hashes[name] = _sha256(destination)
    worlds = tuple(problem.corner_parameters)
    protocol = {"evidence_role": "two_continuous_parameters_development_only", "public_problem": asdict(problem),
                "worlds": worlds, "policies": ["uniform_without_replacement", "known_precision_order"],
                "seeds_per_world_policy": seeds, "seed_start": seed_start, "seed_indices": list(range(seed_start, seed_start+seeds)), "nested_budgets": budgets,
                "learner_parameters": parameters, "quantization_resolution": resolution,
                "source_hashes": source_hashes,
                "environment": {"python": sys.version, "numpy": np.__version__, "scipy": scipy.__version__},
                "sampling_order_seed": "SeedSequence([680217, seed])",
                "raw_sampler_seed": "world_index*10000 + seed; identical across the two policies",
                "independent_external_evaluation_calls": 0,
                "scope": "Gaussian conditional law, known relative scales and objectives, two unknown common parameters",
                "numerical_scope": "continuous-domain outer cover with outward arithmetic; intervals contain returned machine floats, not a proof of exact Gaussian RNG",
                "pairing": "policies share design-specific innovations; budgets are prefixes; neither rows nor worlds are an iid population sample",
                "failure_policy": "abort and retain every reserved charge; no automatic replay",
                "truth_access": "all budget recommendations saved before evaluation; no truth-dependent sampling or acceptance"}
    _atomic_json(output / "protocol.json", protocol)
    started, rows = time.monotonic(), []
    counts = {"online_reserved": 0, "online_completed": 0, "independent_evaluation_calls": 0}
    unique_scenarios = set()
    context = {"operation": "initialization"}
    try:
        with (output / "execution_events.jsonl").open("w", encoding="utf-8") as handle:
            for world_index, (theta, variance) in enumerate(worlds):
                for seed in range(seed_start, seed_start+seeds):
                    random_order = tuple(int(key) for key in np.random.default_rng(
                        np.random.SeedSequence([680217, seed])).permutation(problem.keys))
                    for policy in protocol["policies"]:
                        run_id = f"world{world_index}_{policy}_seed{seed}"
                        order = random_order if policy == "uniform_without_replacement" else tuple(sorted(
                            problem.keys, key=lambda key: (problem.standard_deviations[key]**2, key)))
                        learner = LocationScaleReferenceLearner(**parameters)
                        sampler = RawLocationScaleSampler(problem, theta, variance, seed=world_index*10000+seed)
                        initial = {"state": learner.state(), "recommendation": learner.recommend()}
                        _atomic_json(output / "initial_states" / f"{run_id}.json", initial)
                        histories, frozen = [], {}
                        run_started = time.monotonic()
                        for iteration, key in enumerate(order[:max(budgets)], 1):
                            prediction = learner.prepare(key)
                            context = {"operation": "online_observe", "run_id": run_id, "iteration": iteration, "key": key}
                            _event(handle, {"state": "online_reserved", **context, "pre_response_prediction": prediction,
                                            "charged_trajectory_calls": 1})
                            counts["online_reserved"] += 1
                            response = float(sampler.observe(key))
                            midpoint, radius = _quantize(response, resolution)
                            raw = {"returned_response_hex": response.hex(), "returned_response_exact": str(F.from_float(response)),
                                   "midpoint": str(midpoint), "radius": str(radius)}
                            _event(handle, {"state": "online_completed", **context, **raw})
                            counts["online_completed"] += 1
                            unique_scenarios.add((world_index, seed, key))
                            state = learner.observe_interval(key, midpoint, radius)
                            record = {"iteration": iteration, "key": key, "prediction": prediction,
                                      "response": raw, "inference_state": state, "recommendation": learner.recommend()}
                            histories.append(record)
                            _event(handle, {"state": "inference_updated", "run_id": run_id, **record})
                            if iteration in budgets:
                                result = {"run_id": run_id, "budget": iteration, "initial": initial,
                                          "terminal_state": state, "recommendation": record["recommendation"],
                                          "online_keys": order[:iteration], "elapsed_seconds": time.monotonic()-run_started}
                                path = output / "recommendations" / f"{run_id}_n{iteration}.json"
                                _atomic_json(path, result)
                                result["recommendation_sha256"] = _sha256(path)
                                frozen[iteration] = result
                                _event(handle, {"state": "recommendation_frozen", "run_id": run_id, "budget": iteration,
                                                "relative_path": str(path.relative_to(output)), "sha256": result["recommendation_sha256"]})
                        # No sampling, model updates or recommendations occur after this point.
                        evaluator = LocationScaleEvaluator(problem, theta, variance)
                        truth = evaluator.truth()
                        probabilities = truth["probability"]
                        feasible = tuple(key for key in problem.keys if probabilities[key] >= 1-float(problem.alpha))
                        optimum = evaluator.all_optimal_portfolios()
                        oracle_portfolios, oracle_hv = optimum["optimal_portfolios"], F(optimum["hypervolume"])
                        for budget, result in frozen.items():
                            selected = result["recommendation"]["keys"]
                            history = histories[:budget]
                            value = _exact_hypervolume(problem.objectives, tuple(key for key in selected if key in feasible))
                            failures = [max(float(F(bound))-probabilities[key] for key, bound in enumerate(
                                item["recommendation"]["lower_probabilities"])) for item in history]
                            first = next((item["iteration"] for item in history if item["recommendation"]["keys"]), None)
                            row = {"run_id": run_id, "world_index": world_index, "theta": str(theta), "variance_multiplier": str(variance),
                                   "seed": seed, "policy": policy, "budget": budget, "true_probabilities": probabilities,
                                   "true_feasible_keys": feasible, "all_oracle_portfolios": oracle_portfolios,
                                   "oracle_hypervolume_exact": str(oracle_hv), "oracle_hypervolume": float(oracle_hv),
                                   "recommendation": result["recommendation"], "terminal_state": result["terminal_state"],
                                   "recommendation_sha256": result["recommendation_sha256"],
                                   "feasible_hypervolume_exact": str(value), "feasible_hypervolume": float(value),
                                   "regret": float(oracle_hv-value), "relative_hypervolume": float(value/oracle_hv) if oracle_hv else None,
                                   "abstention": not selected, "unsafe_terminal": any(key not in feasible for key in selected),
                                   "unsafe_anytime": any(key not in feasible for item in history for key in item["recommendation"]["keys"]),
                                   "true_parameter_excluded_anytime": any(not _contains(item["inference_state"], theta, variance) for item in history),
                                   "probability_band_failure_with_1e_12_diagnostic_tolerance": max(failures) > 1e-12,
                                   "maximum_probability_lower_minus_truth": max(failures), "first_nonempty_iteration": first,
                                   "initial_candidate_count": len(initial["recommendation"]["candidate_keys"]),
                                   "terminal_candidate_count": len(result["recommendation"]["candidate_keys"]),
                                   "online_keys": result["online_keys"], "elapsed_seconds": result["elapsed_seconds"]}
                            rows.append(row)
                            _atomic_json(output / "evaluations" / f"{run_id}_n{budget}.json", row)
                        print(run_id + " completed", flush=True)
    except BaseException as error:
        _atomic_json(output / "failure.json", {"exception": type(error).__name__, **context, "counts": counts,
                                              "reserved_calls_remain_charged": True})
        raise
    aggregates = []
    for policy in protocol["policies"]:
        for budget in budgets:
            subset = [row for row in rows if row["policy"] == policy and row["budget"] == budget]
            aggregates.append({"policy": policy, "budget": budget, "rows": len(subset),
                **{name: sum(row[name] for row in subset) for name in (
                    "abstention", "unsafe_terminal", "unsafe_anytime", "true_parameter_excluded_anytime",
                    "probability_band_failure_with_1e_12_diagnostic_tolerance")},
                **{"mean_"+name: float(np.mean([row[name] for row in subset])) for name in (
                    "regret", "relative_hypervolume", "terminal_candidate_count", "elapsed_seconds")}})
    summary = {"evidence_role": protocol["evidence_role"], "runs": len(rows)//len(budgets), "nested_terminal_rows": len(rows),
               "counts": counts, "unique_generated_online_scenarios": len(unique_scenarios),
               "elapsed_seconds": time.monotonic()-started, "aggregates": aggregates,
               "protocol_sha256": _sha256(output / "protocol.json"), "source_hashes": source_hashes,
               "all_online_keys_unique_within_run": all(len(row["online_keys"]) == len(set(row["online_keys"])) for row in rows),
               "interpretation": "four fixed Gaussian worlds; known relative scales; small paired development study, no novel acquisition or rare-error-rate claim"}
    _atomic_json(output / "run_results.json", rows)
    _atomic_json(output / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=4)
    parser.add_argument("--seed-start", type=int, default=0)
    parser.add_argument("--budgets", type=int, nargs="+", default=[12, 24])
    parser.add_argument("--max-boxes", type=int, default=128)
    parser.add_argument("--max-profile-evaluations", type=int, default=512)
    args = parser.parse_args()
    print(json.dumps(run(args.output, seeds=args.seeds, seed_start=args.seed_start, budgets=tuple(args.budgets), max_boxes=args.max_boxes,
                         max_profile_evaluations=args.max_profile_evaluations), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
