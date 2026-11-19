#!/usr/bin/env python3
"""Independent mathematical sanity checks for OR_ConstrainedBiObjectives.

These are small reproductions of mathematical mechanisms identified by a static
source review on 2026-09-08. They DO NOT import the project, rerun its experiments,
or establish how frequently a failure occurred in any archived run.

Requires: Python >= 3.10, numpy, scipy.
Run: python independent_sanity_checks.py --output sanity_check_results.json

Relevant reviewed source paths in the ingolstadt21-case-study branch:
  GPR_KG_Code/prequential_new_design_evsi.py
  GPR_KG_Code/b5_response_free_math.py
  GPR_KG_Code/prequential_variance_expert_aggregation.py
  GPR_KG_Code/prequential_component_specialist_variance_pool.py
  Final_Revised_Manuscript_OR.tex
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from scipy.spatial.distance import cdist
from scipy.stats import norm


def radical_inverse(index: int, base: int) -> float:
    if index < 1 or base < 2:
        raise ValueError("Require index >= 1 and base >= 2.")
    value, factor = 0.0, 1.0 / base
    while index:
        index, digit = divmod(index, base)
        value += digit * factor
        factor /= base
    return value


def nondominated(points: np.ndarray) -> np.ndarray:
    """Minimization; weak improvement in all and strict in at least one."""
    keep = []
    for i, point in enumerate(points):
        dominates = np.all(points <= point, axis=1) & np.any(points < point, axis=1)
        if not np.any(dominates):
            keep.append(i)
    return points[keep]


def hausdorff(left: np.ndarray, right: np.ndarray) -> float:
    distances = cdist(left, right)
    return float(max(distances.min(axis=0).max(), distances.min(axis=1).max()))


def run_checks() -> dict:
    first = np.array([radical_inverse(1, b) for b in (2, 3, 5)])
    points = np.vstack([first, 1.0 - first])
    innovations = norm.ppf(points)
    assert np.all(innovations[:, 0] == 0.0)

    def mixture_cdf(value: float) -> float:
        return float(0.5 * norm.cdf(value) + 0.5 * norm.cdf(value / 3.0))

    target, threshold = 0.95, 3.75
    exact_probability = mixture_cdf(threshold)
    matched_probability = float(norm.cdf(threshold / math.sqrt(5.0)))
    exact_quantile = brentq(lambda q: mixture_cdf(q) - target, 0.0, 10.0)
    assert exact_probability < target < matched_probability

    n = 1000
    # Unit Gaussian prior and noise; every sampled feature is e1.
    posterior_covariance = np.diag([1.0 / (1.0 + n), 1.0])
    # Bayes MSE, NOT a claim equating fixed-parameter frequentist MSE with variance.
    bayes_mse = float(np.trace(posterior_covariance))
    assert bayes_mse >= 1.0

    # Distinct full designs within one homogeneous cell, with a known true mean.
    # A fresh prior pseudo-count is used for every individual one-call estimate.
    prior_weight, initial_variance, true_variance = 1.0, 4.0, 1.0
    pooled_limit = (prior_weight * initial_variance + true_variance) / (prior_weight + 1.0)
    assert pooled_limit != true_variance

    truth = np.array([[1.0, 0.0], [0.0, 2.0], [1.0, 1.0]])
    true_front = nondominated(truth)
    pareto_rows = []
    for epsilon in (0.1, 0.01, 0.001, 1e-6):
        estimate = truth.copy()
        estimate[2, 0] -= epsilon
        estimated_front = nondominated(estimate)
        distance = hausdorff(true_front, estimated_front)
        assert distance >= 1.0
        pareto_rows.append({
            "uniform_coordinate_error": epsilon,
            "estimated_front_cardinality": len(estimated_front),
            "hausdorff_distance": distance,
        })

    # Growing-instance cell-occupancy counterexample: K=k^4, N=k^2,
    # with k occupied cells, each containing k distinct sampled designs.
    occupancy_rows = [{
        "k": k, "total_cells": k**4, "total_calls": k**2,
        "occupied_cells": k, "calls_per_occupied_cell": k,
        "N_over_K": 1.0 / k**2, "max_cell_share": 1.0 / k,
    } for k in (10, 100, 1000)]

    return {
        "scope": "Independent mathematical checks, not repository experiment reproduction",
        "review_date": "2026-09-08",
        "two_fantasy_halton": {
            "probability_points": points.tolist(),
            "standard_normal_innovations": innovations.tolist(),
            "second_moments": np.mean(innovations**2, axis=0).tolist(),
            "first_output_innovation_identically_zero": True,
        },
        "gaussian_mixture_semantics": {
            "distribution": "0.5*N(0,1) + 0.5*N(0,9)",
            "threshold": threshold,
            "required_feasibility": target,
            "exact_feasibility_probability": exact_probability,
            "moment_matched_gaussian_feasibility_probability": matched_probability,
            "exact_95_percent_quantile": float(exact_quantile),
            "moment_matched_95_percent_quantile": float(norm.ppf(target) * math.sqrt(5.0)),
            "classification_flips": True,
        },
        "missing_excitation": {
            "sample_count": n,
            "posterior_covariance": posterior_covariance.tolist(),
            "bayes_mean_squared_error": bayes_mse,
        },
        "one_call_individual_shrinkage": {
            "prior_weight": prior_weight,
            "initial_variance": initial_variance,
            "true_variance": true_variance,
            "pooled_expectation_and_large_cell_limit": pooled_limit,
        },
        "pareto_discontinuity": {
            "true_points": truth.tolist(),
            "true_front": true_front.tolist(),
            "gap_between_true_pareto_points": float(np.linalg.norm(true_front[0] - true_front[1])),
            "perturbations": pareto_rows,
        },
        "cell_occupancy_counterexample": occupancy_rows,
        "local_information_bound_direction": {
            "total_calls": 100,
            "local_calls": 25,
            "inverse_sqrt_total": 0.1,
            "inverse_sqrt_local": 0.2,
            "correct_relation": "1/sqrt(local_calls) >= 1/sqrt(total_calls)",
        },
        "rare_event_illustration": {
            "scope": "Identical fixed-design success probability only; not pooling unrelated designs",
            "all_successes_for_95pct_lower_bound_at_95pct_confidence": math.ceil(math.log(0.05) / math.log(0.95)),
            "per_design_all_successes_for_three_Bonferroni_adjusted_designs": math.ceil(math.log(0.05 / 3.0) / math.log(0.95)),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional JSON output path")
    args = parser.parse_args()
    payload = json.dumps(run_checks(), ensure_ascii=False, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload + "\n", encoding="utf-8")
    print(payload)


if __name__ == "__main__":
    main()
