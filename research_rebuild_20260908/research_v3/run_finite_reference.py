"""Bounded development experiments for the genuinely finite reference family."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
import scipy
from scipy.stats import beta
from scipy.special import ndtr

try:
    from .finite_reference import (FiniteReferenceLearner, GaussianEnvironment, make_reference_family,
                                   best_portfolio, SCORE_TIE_ATOL, SCORE_TIE_RTOL)
except ImportError:
    from finite_reference import (FiniteReferenceLearner, GaussianEnvironment, make_reference_family,
                                  best_portfolio, SCORE_TIE_ATOL, SCORE_TIE_RTOL)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def _event(handle, payload: dict) -> None:
    handle.write(json.dumps(payload, ensure_ascii=False, allow_nan=False) + "\n")
    handle.flush()
    os.fsync(handle.fileno())


def run(output: Path, *, seeds: int = 100, budget: int = 12, q: int = 3, evaluation_draws: int = 2048) -> dict:
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("Finite-reference outputs are immutable; choose a new directory. Automatic resume is not implemented.")
    family = make_reference_family()
    if not 1 <= budget <= len(family.keys) or seeds < 1 or evaluation_draws < 1 or not 1 <= q <= 3:
        raise ValueError("Positive run counts and a budget within the finite capacity are required")
    output.mkdir(parents=True, exist_ok=False)
    source_paths = [Path(__file__).resolve(), Path(__file__).resolve().with_name("finite_reference.py")]
    protocol = {"evidence_role": "development_only", "seeds_per_cell": seeds,
                "budget": budget, "q": q, "alpha": .05, "delta": .05,
                "evaluation_draws_per_recommendation": evaluation_draws,
                "truth_parameter_sampling": "independent_uniform_draw_from_24_parameter_family_for_each_seed_block",
                "truth_parameter_seed_rule": "SeedSequence([39127, seed, 5])",
                "online_seed_rule": "environment seed=810000+seed; SeedSequence([environment_seed,key,0])",
                "evaluation_seed_rule": "SeedSequence([environment_seed,key,1])",
                "paired_policies_and_regimes_share_seed_blocks": True,
                "statistical_estimand": "average_over_uniform_parameter_draw_and_independent_run_innovations_not_worst_case",
                "source_hashes": {path.name: _sha256(path) for path in source_paths},
                "environment": {"python": sys.version, "platform": sys.platform,
                                "numpy": np.__version__, "scipy": scipy.__version__},
                "family_arrays_sha256": {name: hashlib.sha256(np.asarray(getattr(family, name), dtype="<f8").tobytes()).hexdigest()
                                         for name in ("features", "means", "covariances")},
                "persistence": "reserved_before_online_observe; raw_response_before_model_update; frozen_recommendation_before_evaluation",
                "resume_supported": False, "existing_output_overwrite_permitted": False,
                "partial_failure_policy": "retain_charged_attempt_and_raw_records; never_automatically_repeat_or_resume"}
    _atomic_json(output / "protocol.json", protocol)
    rows, started = [], time.monotonic()
    execution_counts = {"online_attempts": 0, "online_completed": 0,
              "evaluation_reserved_trajectories": 0, "evaluation_completed_trajectories": 0}
    context = {"operation": "initialization"}
    try:
        with ((output / "online_history.jsonl").open("w", encoding="utf-8") as history_file,
              (output / "execution_events.jsonl").open("w", encoding="utf-8") as event_file):
            for regime in ("correct_gaussian", "same_moments_tail_mixture"):
                for seed in range(seeds):
                    truth_rng = np.random.default_rng(np.random.SeedSequence([39127, seed, 5]))
                    truth_index = int(truth_rng.integers(family.hypothesis_count))
                    for policy in ("uniform", "decision_information"):
                        run_id = f"{regime}_seed{seed}_{policy}"
                        learner = FiniteReferenceLearner(family, portfolio_capacity=q)
                        environment = GaussianEnvironment(family, truth_index=truth_index, seed=810000 + seed, regime=regime)
                        action_rng = np.random.default_rng(np.random.SeedSequence([seed, 13]))
                        for iteration in range(budget):
                            key = learner.select(policy, action_rng)
                            context = {"operation": "online_observe", "run_id": run_id, "key": key, "attempt": iteration + 1}
                            _event(event_file, {"state": "online_reserved", **context,
                                "charged_online_trajectory_calls": 1,
                                "simulator_seed_entropy": [810000 + seed, key, 0],
                                "pre_response_log_mixture_weights": learner.log_weights.tolist(),
                                "predictive_family_arrays_sha256": protocol["family_arrays_sha256"]})
                            execution_counts["online_attempts"] += 1
                            try:
                                response = environment.observe(key)
                            except BaseException as error:
                                _event(event_file, {"state": "online_failed", **context,
                                    "failure_type": type(error).__name__, "charged_online_trajectory_calls": 1,
                                    "key_remains_consumed": True})
                                raise
                            _event(event_file, {"state": "online_completed", **context,
                                               "joint_raw_response": response.tolist()})
                            execution_counts["online_completed"] += 1
                            context["operation"] = "model_update"
                            record = learner.observe(key, response)
                            _event(history_file, {"seed": seed, "regime": regime, "policy": policy, **record})
                        recommendation = learner.recommend(q)
                        recommendation_path = output / "recommendations" / f"{run_id}.json"
                        _atomic_json(recommendation_path, {"run_id": run_id,
                            "recommendation": asdict(recommendation), "online_budget": budget,
                            "inference_scope": "finite_family_conditional_float64_enumeration_without_interval_arithmetic_certificate"})
                        frozen_hash = _sha256(recommendation_path)
                        _event(event_file, {"state": "recommendation_frozen", "run_id": run_id,
                            "recommendation_relative_path": str(recommendation_path.relative_to(output)),
                            "recommendation_sha256": frozen_hash})
                        regret_bound = learner.regret_upper_bound(recommendation, q)
                        context = {"operation": "independent_evaluation", "run_id": run_id}
                        evaluation_count = len(recommendation.keys) * evaluation_draws
                        _event(event_file, {"state": "evaluation_reserved", **context,
                            "recommendation_sha256": frozen_hash,
                            "reserved_independent_trajectory_calls": evaluation_count,
                            "evaluation_stream": 1})
                        execution_counts["evaluation_reserved_trajectories"] += evaluation_count
                        evaluation = environment.evaluate(recommendation, q=q, alpha=learner.alpha, independent_draws=evaluation_draws)
                        _atomic_json(output / "evaluations" / f"{run_id}.json", evaluation)
                        execution_counts["evaluation_completed_trajectories"] += evaluation_count
                        _event(event_file, {"state": "evaluation_completed", **context,
                            "independent_trajectory_calls": evaluation_count})
                        truth_p = np.array(evaluation["true_probabilities"])
                        false_bound_at_any_time = any(np.any(np.array(record["lower_probabilities"]) > truth_p + 1e-12) for record in learner.history)
                        false_certification_at_any_time = any(np.any((np.array(record["lower_probabilities"]) >= 1 - learner.alpha + 1e-12) &
                                                                     (truth_p < 1 - learner.alpha)) for record in learner.history)
                        reference_eliminated = truth_index not in learner.history[-1]["active_hypotheses"]
                        rows.append({"seed": seed, "policy": policy, "budget": budget,
                                     "unique_online_design_count": len(set(learner.observed_keys)),
                                     "recommendation": asdict(recommendation), "evaluation": evaluation,
                                     "active_hypothesis_count": int(np.count_nonzero(learner.active)),
                                     "reference_parameter_eliminated": reference_eliminated,
                                     "finite_family_regret_upper_bound": regret_bound,
                                     "simultaneous_lower_bound_failure": false_bound_at_any_time,
                                     "any_false_certification_at_any_time": false_certification_at_any_time})
    except BaseException as error:
        _atomic_json(output / "failure.json", {"status": "failed_no_automatic_replay", **context,
            "failure_type": type(error).__name__, "counts": execution_counts,
            "unknown_physical_completion_is_not_replaced": True})
        raise
    summaries = []
    for regime in ("correct_gaussian", "same_moments_tail_mixture"):
        for policy in ("uniform", "decision_information"):
            selected = [row for row in rows if row["policy"] == policy and row["evaluation"]["regime"] == regime]
            n = len(selected)
            counts = {name: sum(bool(row["evaluation"][name]) for row in selected)
                      for name in ("any_unsafe_recommendation", "abstained")}
            bad = counts["any_unsafe_recommendation"]
            summaries.append({"regime": regime, "policy": policy, "runs": n,
                              "online_trajectories": n * budget,
                              "independent_evaluation_trajectories": sum(sum(item["draws"] for item in row["evaluation"]["independent_evaluation"]) for row in selected),
                              "truth_in_declared_family": regime == "correct_gaussian",
                              **counts, "unsafe_recommendation_rate": bad / n,
                              "unsafe_rate_one_sided_95pct_binomial_upper": float(beta.ppf(.95, bad + 1, n - bad)) if bad < n else 1.,
                              "abstention_rate": counts["abstained"] / n,
                              "mean_portfolio_size": float(np.mean([row["evaluation"]["portfolio_size"] for row in selected])),
                              "mean_feasible_hypervolume_regret": float(np.mean([row["evaluation"]["feasible_hypervolume_regret"] for row in selected])),
                              "mean_oracle_hypervolume": float(np.mean([row["evaluation"]["oracle_hypervolume"] for row in selected])),
                              "mean_finite_family_regret_upper_bound_when_nonempty": float(np.mean([row["finite_family_regret_upper_bound"] for row in selected if row["finite_family_regret_upper_bound"] is not None])) if any(row["finite_family_regret_upper_bound"] is not None for row in selected) else None,
                              "any_false_certification_at_any_time_count": sum(row["any_false_certification_at_any_time"] for row in selected),
                              "simultaneous_lower_bound_failure_count": sum(row["simultaneous_lower_bound_failure"] for row in selected),
                              "reference_parameter_elimination_count": sum(row["reference_parameter_eliminated"] for row in selected)})
    paired = []
    for regime in ("correct_gaussian", "same_moments_tail_mixture"):
        differences = []
        for seed in range(seeds):
            group = {row["policy"]: row["evaluation"]["feasible_hypervolume_regret"]
                     for row in rows if row["seed"] == seed and row["evaluation"]["regime"] == regime}
            differences.append(group["decision_information"] - group["uniform"])
        paired.append({"regime": regime, "metric": "regret_decision_information_minus_uniform",
                       "mean": float(np.mean(differences)),
                       "monte_carlo_standard_error": float(np.std(differences, ddof=1) / np.sqrt(seeds)) if seeds > 1 else None,
                       "development_only": True})
    z = (family.threshold - family.means[:, :, 2]) / np.sqrt(family.covariances[:, :, 2, 2])
    mixture_p = .5 * ndtr(z / np.sqrt(.2)) + .5 * ndtr(z / np.sqrt(1.8))
    gaussian_portfolios = family.model_optimal_portfolios(alpha=.05, q=q)
    mixture_portfolios = tuple(best_portfolio(family.means[h], tuple(int(key) for key in np.flatnonzero(mixture_p[h] >= .95)), q)[0]
                               for h in range(family.hypothesis_count))
    total_evaluation = sum(sum(item["draws"] for item in row["evaluation"]["independent_evaluation"]) for row in rows)
    result = {"evidence_type": "bounded_finite_family_development_experiment", "experiment_purpose": "development_correction_not_confirmatory", "elapsed_seconds": time.monotonic() - started,
              "execution_protocol_sha256": _sha256(output / "protocol.json"),
              "source_hashes": protocol["source_hashes"], "environment": protocol["environment"],
              "truth_parameter_sampling": protocol["truth_parameter_sampling"],
              "statistical_estimand": protocol["statistical_estimand"],
              "persistence_counts": execution_counts,
              "hypotheses": family.hypothesis_count, "designs": len(family.keys), "seeds_per_cell": seeds,
              "budget": budget, "q": q, "delta": .05, "alpha": .05, "independent_evaluation_draws_per_recommendation": evaluation_draws,
              "total_runs": len(rows), "total_online_calls": len(rows) * budget,
              "total_independent_evaluation_trajectories": total_evaluation,
              "total_online_and_evaluation_trajectories": len(rows) * budget + total_evaluation,
              "evaluation_cost_is_separate_from_online_policy_budget": True,
              "score_tie_breaking": {"atol": SCORE_TIE_ATOL, "rtol": SCORE_TIE_RTOL, "rule": "minimum exact integer key among numerical ties"},
              "decision_relevance_rule": "different complete feasible-optimal q portfolios or different design feasibility classifications",
              "all_exact_keys_unique_within_each_run": all(row["unique_online_design_count"] == budget for row in rows),
              "joint_output_dimension": 3, "nonzero_output_correlations": True,
              "numerical_method": "Complete finite enumeration in float64 with conservative 1e-12 threshold guards; no interval-arithmetic certification of rounding error is claimed.",
              "misspecification_preserves_means_and_covariances": True,
              "misspecification_changes_feasibility_labels": int(np.count_nonzero((family.probabilities() >= .95) != (mixture_p >= .95))),
              "misspecification_changes_optimal_portfolios": sum(left != right for left, right in zip(gaussian_portfolios, mixture_portfolios)),
              "misspecification_scope": "Probability-bound calibration stress; no claim of terminal Pareto-front or optimal-portfolio migration.",
              "mixture_weights": [.5, .5], "mixture_variance_multipliers": [.2, 1.8],
              "scope": "Coverage is a mathematical property under the declared finite family. Monte Carlo rates are average-case development diagnostics, not a proof or a worst-case performance guarantee. The tail mixture is outside the family and has no coverage guarantee.",
              "summaries": summaries, "paired_policy_comparisons": paired}
    _atomic_json(output / "run_results.json", rows)
    _atomic_json(output / "summary.json", result)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "outputs" / "r0_reference_revised")
    parser.add_argument("--seeds", type=int, default=100)
    parser.add_argument("--budget", type=int, default=12)
    parser.add_argument("--q", type=int, default=3)
    parser.add_argument("--evaluation-draws", type=int, default=2048)
    args = parser.parse_args()
    print(json.dumps(run(args.output, seeds=args.seeds, budget=args.budget, q=args.q, evaluation_draws=args.evaluation_draws), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
