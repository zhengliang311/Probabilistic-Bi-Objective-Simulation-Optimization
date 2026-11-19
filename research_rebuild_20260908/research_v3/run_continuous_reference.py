"""Small, predeclared development check for a continuous location parameter.

Only the scalar common location is unknown; objective means and the
heteroscedastic standard deviations are public. This is not the sparse
unknown-scale model or a performance comparison of acquisition policies.
"""
from __future__ import annotations

import argparse
from fractions import Fraction
import hashlib
from itertools import combinations
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
import scipy
from scipy.special import ndtr

try:
    from .continuous_reference import ContinuousLocationLearner
except ImportError:
    from continuous_reference import ContinuousLocationLearner


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _jsonable(value):
    if isinstance(value, Fraction):
        return str(value)
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, dict):
        return {str(key): _jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    return value


def _atomic_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(_jsonable(payload), handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _event(handle, payload: dict) -> None:
    handle.write(json.dumps(_jsonable(payload), ensure_ascii=False, allow_nan=False) + "\n")
    handle.flush()
    os.fsync(handle.fileno())


def _quantize(response: float, resolution: Fraction) -> tuple[Fraction, Fraction]:
    """Deterministically enclose the returned float using exact rational arithmetic."""
    exact_returned_value = Fraction.from_float(float(response))
    midpoint = round(exact_returned_value / resolution) * resolution
    radius = resolution / 2
    if abs(exact_returned_value - midpoint) > radius:
        raise ArithmeticError("Exact quantization enclosure failed")
    return midpoint, radius


class _ScalarEnvironment:
    """Raw Gaussian or same-moment mixture noise; evaluator data stay private."""

    def __init__(self, means, standard_deviations, theta: Fraction, *, seed: int, regime: str):
        self._means = tuple(means)
        self._standard_deviations = tuple(standard_deviations)
        self._theta = theta
        self._seed = seed
        self._regime = regime
        self._used = set()
        self._evaluation_used = set()

    def _draw(self, key: int, stream: int, repetition: int = 0) -> float:
        rng = np.random.default_rng(np.random.SeedSequence([924017, self._seed, key, stream, repetition]))
        innovation = float(rng.standard_normal())
        if self._regime == "same_moments_tail_mixture":
            multiplier = .2 if int(rng.integers(2)) == 0 else 1.8
            innovation *= float(np.sqrt(multiplier))
        elif self._regime != "correct_gaussian":
            raise ValueError("Unknown predeclared response regime")
        return float(self._means[key]) + float(self._theta) + float(self._standard_deviations[key]) * innovation

    def observe(self, key: int) -> float:
        if type(key) is not int or not 0 <= key < len(self._means):
            raise ValueError("Unknown exact integer key")
        if key in self._used:
            raise ValueError("An online design cannot be repeated")
        self._used.add(key)  # A failed physical attempt also consumes its key.
        return self._draw(key, 0)

    def independent_evaluation(self, key: int, repetition: int) -> float:
        if type(key) is not int or not 0 <= key < len(self._means) or type(repetition) is not int or repetition < 0:
            raise ValueError("Independent evaluation requires an exact key and nonnegative repetition")
        if (key, repetition) in self._evaluation_used:
            raise ValueError("An independent evaluation scenario cannot be replayed")
        self._evaluation_used.add((key, repetition))
        return self._draw(key, 1, repetition)

    def exact_probabilities(self, threshold: Fraction) -> np.ndarray:
        z = np.array([(float(threshold) - float(mean) - float(self._theta)) / float(sd)
                      for mean, sd in zip(self._means, self._standard_deviations)])
        if self._regime == "correct_gaussian":
            return ndtr(z)
        return .5 * ndtr(z / np.sqrt(.2)) + .5 * ndtr(z / np.sqrt(1.8))


def _exact_hypervolume(objectives, keys) -> Fraction:
    area, previous_second = Fraction(0), Fraction(1)
    for key in sorted(keys, key=lambda key: (objectives[key][0], objectives[key][1], key)):
        first, second = objectives[key]
        if second < previous_second:
            area += (1 - first) * (previous_second - second)
            previous_second = second
    return area


def _oracle(objectives, feasible_keys, capacity: int) -> tuple[tuple[int, ...], Fraction]:
    best, value = (), Fraction(0)
    for size in range(1, min(capacity, len(feasible_keys)) + 1):
        for subset in combinations(feasible_keys, size):
            candidate = _exact_hypervolume(objectives, subset)
            if candidate > value:
                best, value = subset, candidate
    return best, value


def _public_problem() -> dict:
    return {"means": tuple(-Fraction(2, 5) + Fraction(key, 50) for key in range(16)),
            "standard_deviations": tuple(Fraction(3 + key % 3, 100) for key in range(16)),
            "objectives": tuple((Fraction(1, 10) + Fraction(4 * key, 75),
                                  Fraction(9, 10) - Fraction(4 * key, 75)) for key in range(16)),
            "theta_bounds": (Fraction(-2, 5), Fraction(2, 5)),
            "threshold": Fraction(0), "alpha": Fraction(1, 20), "capacity": 3}


def run(output: Path, *, seeds: int = 10, budget: int = 12, evaluation_draws: int = 64) -> dict:
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Continuous-reference outputs cannot be overwritten or resumed; choose a new directory")
    if any(type(value) is not int or value < 1 for value in (seeds, budget, evaluation_draws)) or budget > 16:
        raise ValueError("Positive integer counts and online budget at most 16 are required")
    problem = _public_problem()
    resolution = Fraction(1, 2**20)
    order = tuple(sorted(range(16), key=lambda key: (problem["standard_deviations"][key]**2, key)))
    output.mkdir(parents=True, exist_ok=False)
    source_paths = (Path(__file__).resolve(), Path(__file__).resolve().with_name("continuous_reference.py"))
    source_hashes = {}
    for source in source_paths:
        snapshot = output / "source_snapshot" / source.name
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(source.read_bytes())
        source_hashes[source.name] = _sha256(snapshot)
    protocol = {"evidence_role": "bounded_continuous_location_development_only", "public_problem": problem,
                "seeds_per_regime": seeds, "budget": budget, "evaluation_draws_per_recommended_point": evaluation_draws,
                "policy": "public_known_precision_order", "policy_order": order,
                "policy_scope": "predeclared_known_scale_information_order_not_a_new_acquisition_method",
                "regimes": ["correct_gaussian", "same_moments_tail_mixture"],
                "mixture_weights": ["1/2", "1/2"], "mixture_variance_multipliers": ["1/5", "9/5"],
                "truth_sampling": "independent_uniform[-1/10,1/10]_per_seed_block; same_theta_paired_across_regimes",
                "truth_seed_entropy": "[53921,seed,9]", "raw_seed_entropy": "[924017,seed,key,stream,repetition]",
                "online_stream": 0, "external_evaluation_stream": 1, "quantization_resolution": resolution,
                "delta": "1/20", "rational_log_threshold_upper": "3", "root_bisection_steps": 64,
                "exponential_positive_series_degree": 32, "source_hashes": source_hashes,
                "environment": {"python": sys.version, "platform": sys.platform, "numpy": np.__version__, "scipy": scipy.__version__},
                "theorem_conditions": "true conditionally Gaussian location law, known scales, predictable normalized q, and observation intervals containing ideal latent responses",
                "numerical_scope": "rational decisions enclose ideal confidence set under interval-containment assumptions; standard floating-point Gaussian RNG is approximate development simulation",
                "observation_interval_scope": "exactly contains returned machine float, not a proof of exact continuous Gaussian random generation",
                "truth_evaluation_scope": "analytic CDF only after terminal recommendation freeze; CDF diagnostics are float64 and do not affect inference or acceptance",
                "external_replication_scope": "online designs sampled once; independent evaluation repeats are separate charged diagnostics and are never used to modify recommendations",
                "resume_supported": False, "existing_output_overwrite_permitted": False,
                "partial_failure_policy": "retain reserved charges and records; abort without automatic replay"}
    _atomic_json(output / "protocol.json", protocol)
    started, rows = time.monotonic(), []
    counts = {"online_reserved": 0, "online_completed": 0, "independent_evaluation_reserved": 0, "independent_evaluation_completed": 0}
    context = {"operation": "initialization"}
    try:
        with (output / "execution_events.jsonl").open("w", encoding="utf-8") as event_file:
            for regime in protocol["regimes"]:
                for seed in range(seeds):
                    run_id = f"{regime}_seed{seed}"
                    truth_rng = np.random.default_rng(np.random.SeedSequence([53921, seed, 9]))
                    theta = Fraction.from_float(float(truth_rng.uniform(-.1, .1)))
                    environment = _ScalarEnvironment(problem["means"], problem["standard_deviations"], theta, seed=seed, regime=regime)
                    learner = ContinuousLocationLearner(**problem)
                    initial = {"state": learner.state(), "recommendation": learner.recommend()}
                    _atomic_json(output / "initial_states" / f"{run_id}.json", initial)
                    histories = []
                    for iteration, key in enumerate(order[:budget], 1):
                        prediction = learner.prepare(key)
                        context = {"operation": "online_observe", "run_id": run_id, "iteration": iteration, "key": key}
                        _event(event_file, {"state": "online_reserved", **context, "pre_response_prediction": prediction,
                                            "charged_trajectory_calls": 1, "seed_entropy": [924017, seed, key, 0, 0]})
                        counts["online_reserved"] += 1
                        response = environment.observe(key)
                        midpoint, radius = _quantize(response, resolution)
                        raw = {"returned_response_float": response, "returned_response_hex": response.hex(),
                               "returned_response_exact": str(Fraction.from_float(response)),
                               "midpoint": str(midpoint), "radius": str(radius)}
                        _event(event_file, {"state": "online_completed", **context, **raw})
                        counts["online_completed"] += 1
                        state = learner.observe_interval(key, midpoint, radius)
                        record = {"iteration": iteration, "key": key, "prediction": prediction, "response": raw,
                                  "inference_state": state, "recommendation": learner.recommend()}
                        histories.append(record)
                        _event(event_file, {"state": "inference_updated", "run_id": run_id, **record})
                    frozen = {"run_id": run_id, "online_calls": budget, "initial": initial,
                              "terminal_state": learner.state(), "recommendation": learner.recommend()}
                    frozen_path = output / "recommendations" / f"{run_id}.json"
                    _atomic_json(frozen_path, frozen)
                    frozen_hash = _sha256(frozen_path)
                    _event(event_file, {"state": "recommendation_frozen", "run_id": run_id,
                                        "relative_path": str(frozen_path.relative_to(output)), "sha256": frozen_hash})
                    # Everything below can access simulator truth; no decision is updated below.
                    context = {"operation": "post_freeze_evaluation", "run_id": run_id}
                    true_probabilities = environment.exact_probabilities(problem["threshold"])
                    feasible = tuple(int(key) for key in np.flatnonzero(true_probabilities >= 1 - float(problem["alpha"])))
                    oracle_keys, oracle_hv = _oracle(problem["objectives"], feasible, problem["capacity"])
                    keys = frozen["recommendation"]["keys"]
                    initial_keys = initial["recommendation"]["keys"]
                    feasible_recommended = tuple(key for key in keys if key in feasible)
                    initial_feasible = tuple(key for key in initial_keys if key in feasible)
                    evaluations = []
                    for key in keys:
                        successes = 0
                        for repetition in range(evaluation_draws):
                            context = {"operation": "independent_evaluation", "run_id": run_id, "key": key, "repetition": repetition}
                            _event(event_file, {"state": "evaluation_reserved", **context, "recommendation_sha256": frozen_hash,
                                                "charged_trajectory_calls": 1, "seed_entropy": [924017, seed, key, 1, repetition]})
                            counts["independent_evaluation_reserved"] += 1
                            response = environment.independent_evaluation(key, repetition)
                            event = bool(response <= float(problem["threshold"]))
                            _event(event_file, {"state": "evaluation_completed", **context,
                                                "raw_response_hex": response.hex(), "raw_response": response, "success": event})
                            counts["independent_evaluation_completed"] += 1
                            successes += int(event)
                        evaluations.append({"key": key, "draws": evaluation_draws, "successes": successes,
                                            "empirical_success_probability": successes / evaluation_draws})
                    false_lower = any(any(float(Fraction(bound)) > true_probabilities[key] + 1e-12
                                          for key, bound in enumerate(record["recommendation"]["lower_probabilities"])) for record in histories)
                    excluded = any(record["inference_state"]["outer_interval"] is None or not
                                   Fraction(record["inference_state"]["outer_interval"][0]) <= theta <= Fraction(record["inference_state"]["outer_interval"][1])
                                   for record in histories)
                    hv = _exact_hypervolume(problem["objectives"], feasible_recommended)
                    first_nonempty = next((record for record in histories if record["recommendation"]["keys"]), None)
                    initial_candidates = initial["recommendation"]["candidate_keys"]
                    terminal_candidates = frozen["recommendation"]["candidate_keys"]
                    row = {"run_id": run_id, "regime": regime, "seed": seed, "budget": budget,
                           "unique_online_keys": list(order[:budget]), "true_theta_exact": str(theta),
                           "true_probabilities": true_probabilities.tolist(), "true_feasible_keys": feasible,
                           "oracle_keys": oracle_keys, "oracle_hypervolume": float(oracle_hv),
                           "initial_recommendation": initial["recommendation"], "terminal_recommendation": frozen["recommendation"],
                           "initial_candidate_count": len(initial_candidates), "terminal_candidate_count": len(terminal_candidates),
                           "newly_accepted_design_count": len(set(terminal_candidates) - set(initial_candidates)),
                           "first_nonempty_iteration": first_nonempty["iteration"] if first_nonempty is not None else None,
                           "first_round_recommendation_matches_terminal": histories[0]["recommendation"]["keys"] == keys,
                           "first_nonempty_recommendation_matches_terminal": first_nonempty["recommendation"]["keys"] == keys if first_nonempty else None,
                           "initial_feasible_hypervolume": float(_exact_hypervolume(problem["objectives"], initial_feasible)),
                           "terminal_feasible_hypervolume": float(hv), "terminal_feasible_hypervolume_regret": float(oracle_hv - hv),
                           "any_unsafe_terminal_recommendation": any(key not in feasible for key in keys),
                           "initial_abstention": not initial_keys, "terminal_abstention": not keys,
                           "true_feasible_exists": bool(feasible), "terminal_abstention_when_true_feasible_exists": bool(feasible) and not keys,
                           "simultaneous_probability_lower_bound_failure": false_lower, "nominal_location_excluded_at_any_time": excluded,
                           "any_unsafe_accepted_design_at_any_time": any(key not in feasible for record in histories for key in record["recommendation"]["candidate_keys"]),
                           "any_unsafe_recommendation_at_any_time": any(key not in feasible for record in histories for key in record["recommendation"]["keys"]),
                           "terminal_interval": learner.state()["outer_interval"], "online_calls": budget,
                           "independent_evaluation_calls": len(keys) * evaluation_draws, "independent_evaluation": evaluations,
                           "recommendation_sha256": frozen_hash}
                    _atomic_json(output / "evaluations" / f"{run_id}.json", row)
                    rows.append(row)
    except BaseException as error:
        _atomic_json(output / "failure.json", {"status": "failed_without_replay", "failure_type": type(error).__name__,
                                              **context, "counts": counts, "reserved_calls_remain_charged": True})
        raise
    summaries = []
    for regime in protocol["regimes"]:
        selected = [row for row in rows if row["regime"] == regime]
        feasible_count = sum(row["true_feasible_exists"] for row in selected)
        abstained_feasible = sum(row["terminal_abstention_when_true_feasible_exists"] for row in selected)
        summaries.append({"regime": regime, "runs": len(selected),
                          "initial_abstention_count": sum(row["initial_abstention"] for row in selected),
                          "terminal_abstention_count": sum(row["terminal_abstention"] for row in selected),
                          "true_feasible_exists_count": feasible_count,
                          "terminal_abstention_when_feasible_exists_count": abstained_feasible,
                          "terminal_abstention_rate_conditional_on_feasible_exists": abstained_feasible / feasible_count if feasible_count else None,
                          "any_unsafe_terminal_recommendation_count": sum(row["any_unsafe_terminal_recommendation"] for row in selected),
                          "simultaneous_probability_lower_bound_failure_count": sum(row["simultaneous_probability_lower_bound_failure"] for row in selected),
                          "nominal_location_excluded_count": sum(row["nominal_location_excluded_at_any_time"] for row in selected),
                          "any_unsafe_accepted_design_at_any_time_count": sum(row["any_unsafe_accepted_design_at_any_time"] for row in selected),
                          "any_unsafe_recommendation_at_any_time_count": sum(row["any_unsafe_recommendation_at_any_time"] for row in selected),
                          "mean_initial_candidate_count": float(np.mean([row["initial_candidate_count"] for row in selected])),
                          "mean_terminal_candidate_count": float(np.mean([row["terminal_candidate_count"] for row in selected])),
                          "mean_newly_accepted_design_count": float(np.mean([row["newly_accepted_design_count"] for row in selected])),
                          "first_nonempty_iteration_counts": {str(value): sum(row["first_nonempty_iteration"] == value for row in selected)
                                                              for value in sorted({row["first_nonempty_iteration"] for row in selected}, key=lambda item: -1 if item is None else item)},
                          "first_round_recommendation_matches_terminal_count": sum(row["first_round_recommendation_matches_terminal"] for row in selected),
                          "first_nonempty_recommendation_matches_terminal_count": sum(row["first_nonempty_recommendation_matches_terminal"] is True for row in selected),
                          "distinct_oracle_portfolios_in_observed_parameter_draws": len({tuple(row["oracle_keys"]) for row in selected}),
                          "distinct_terminal_portfolios_in_observed_parameter_draws": len({tuple(row["terminal_recommendation"]["keys"]) for row in selected}),
                          "mean_initial_feasible_hypervolume": float(np.mean([row["initial_feasible_hypervolume"] for row in selected])),
                          "mean_terminal_feasible_hypervolume": float(np.mean([row["terminal_feasible_hypervolume"] for row in selected])),
                          "mean_terminal_feasible_hypervolume_regret": float(np.mean([row["terminal_feasible_hypervolume_regret"] for row in selected])),
                          "online_calls": sum(row["online_calls"] for row in selected),
                          "independent_evaluation_calls": sum(row["independent_evaluation_calls"] for row in selected)})
    summary = {"evidence_role": "bounded_continuous_location_development_only", "total_runs": len(rows),
               "elapsed_seconds": time.monotonic() - started, "protocol_sha256": _sha256(output / "protocol.json"),
               "source_hashes": source_hashes, "execution_counts": counts,
               "total_online_calls": counts["online_reserved"], "total_independent_evaluation_calls": counts["independent_evaluation_reserved"],
               "total_trajectory_calls": counts["online_reserved"] + counts["independent_evaluation_reserved"],
               "all_online_keys_unique": all(len(set(row["unique_online_keys"])) == budget for row in rows),
               "distinct_oracle_portfolios_across_observed_regimes_and_parameters": len({tuple(row["oracle_keys"]) for row in rows}),
               "same_oracle_portfolio_for_every_observed_regime_and_parameter": len({tuple(row["oracle_keys"]) for row in rows}) == 1,
               "initial_domain_deliberately_has_no_accepted_design": True,
               "scope": protocol["theorem_conditions"], "floating_point_simulation_limitation": protocol["observation_interval_scope"],
               "interpretation": "one unknown continuous location with known heteroscedastic scales; not high-dimensional sparse unknown-scale inference, not a strategy superiority experiment",
               "misspecification_interpretation": "same first two moments do not preserve Gaussian tails; this regime is outside the coverage theorem",
               "statistics": "paired seed blocks across regimes; small-sample development summaries do not establish rare-error rates or worst-case performance",
               "summaries": summaries}
    _atomic_json(output / "run_results.json", rows)
    _atomic_json(output / "summary.json", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "outputs" / "continuous_location_development")
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--budget", type=int, default=12)
    parser.add_argument("--evaluation-draws", type=int, default=64)
    args = parser.parse_args()
    print(json.dumps(run(args.output, seeds=args.seeds, budget=args.budget, evaluation_draws=args.evaluation_draws), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
