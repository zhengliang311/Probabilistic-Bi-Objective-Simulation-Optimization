#!/usr/bin/env python3
"""Deterministic mathematical fixtures for the v2 research proposal.

This is not the proposed optimizer, a simulation study, a library benchmark,
or a statistical proof. It makes no external requests and imports no project
code or truth modules. Run from the package root:
    python checks/structural_sanity_checks.py --output checks/structural_sanity_results.json
Dependencies: NumPy, SciPy.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path
from typing import Callable, Any

import numpy as np
from scipy.special import ndtr
from scipy.stats import norm


def require(condition: bool, message: str) -> None:
    if not bool(condition):
        raise AssertionError(message)


def close(a: Any, b: Any, *, atol: float = 1e-10) -> None:
    require(np.allclose(a, b, rtol=1e-10, atol=atol), f"Not close: {a!r} vs {b!r}")


def walsh_fixture() -> tuple[np.ndarray, np.ndarray]:
    x = np.array(list(itertools.product((-1.0, 1.0), repeat=8)))
    columns = [np.ones(len(x))]
    columns.extend(x[:, j] for j in range(8))
    columns.extend(x[:, j] * x[:, k] for j in range(8) for k in range(j + 1, 8))
    return x, np.column_stack(columns)


def public_walsh_orthogonality() -> dict[str, Any]:
    x, h = walsh_fixture()
    gram = h.T @ h / len(h)
    error = float(np.max(np.abs(gram - np.eye(h.shape[1]))))
    close(error, 0.0)
    close(h[:, 1:].mean(axis=0), 0.0)
    return {"unique_designs": len(x), "dictionary_columns": h.shape[1],
            "max_gram_identity_error": error}


def pure_interaction_is_not_additive() -> dict[str, Any]:
    x, _ = walsh_fixture()
    y = x[:, 0] * x[:, 1]
    additive = np.column_stack((np.ones(len(x)), x))
    beta = np.linalg.lstsq(additive, y, rcond=None)[0]
    mse = float(np.mean((y - additive @ beta) ** 2))
    correlations = x.T @ y / len(x)
    close(correlations, 0.0)
    close(mse, 1.0)
    full = np.column_stack((additive, y))
    best = np.linalg.lstsq(full, y, rcond=None)[0]
    close(np.mean((y - full @ best) ** 2), 0.0)
    return {"all_main_effect_correlations_zero": True,
            "best_additive_mse": mse, "interaction_fit_mse": float(np.mean((y - full @ best) ** 2))}


def reference_orthogonality_does_not_imply_sample_information() -> dict[str, Any]:
    x, _ = walsh_fixture()
    selected = x[x[:, 0] == x[:, 1]]
    z = selected[:, :2]
    eigenvalues = np.linalg.eigvalsh(z.T @ z / len(z))
    close(eigenvalues, [0.0, 2.0])
    require(len(np.unique(selected, axis=0)) == len(selected), "Duplicate exact designs")
    return {"unique_selected_designs": len(selected),
            "empirical_eigenvalues": eigenvalues.tolist(),
            "interpretation": "A unique-design subset can destroy information despite a public orthogonal basis."}


def dominant_frequency_need_not_be_low() -> dict[str, Any]:
    n = 32
    t = np.arange(n)
    basis = np.column_stack([np.ones(n)] + [
        math.sqrt(2) * np.cos(np.pi * (t + .5) * k / n) for k in range(1, n)])
    close(basis.T @ basis / n, np.eye(n))
    y = basis[:, 5]
    low = basis[:, :4]
    beta = np.linalg.lstsq(low, y, rcond=None)[0]
    mse = float(np.mean((y - low @ beta) ** 2))
    close(mse, 1.0)
    return {"true_single_frequency_index": 5,
            "retained_low_frequency_indices": [0, 1, 2, 3], "truncation_mse": mse}


def sparse_log_variance_not_sparse_variance() -> dict[str, Any]:
    n = 4096
    t = 2 * np.pi * np.arange(n) / n
    eta = 0.8 * np.cos(t)
    variance = np.exp(eta)
    second_harmonic_eta = float(2 * np.mean(eta * np.cos(2 * t)))
    second_harmonic_variance = float(2 * np.mean(variance * np.cos(2 * t)))
    close(second_harmonic_eta, 0.0)
    require(second_harmonic_variance > .1, "Expected extra harmonic not found")
    return {"log_variance_second_harmonic": second_harmonic_eta,
            "variance_second_harmonic": second_harmonic_variance}


def covariance_consistent_reparameterization() -> dict[str, Any]:
    t = np.linspace(-1.0, 1.0, 13)
    h = np.column_stack((np.ones(len(t)), t, t**2))
    y = np.sin(t) + .2 * t**2
    a = np.array([[1.0, .3, .0], [.0, 2.0, .2], [.1, .0, .5]])
    prior_precision = np.diag([.4, .7, 1.2])
    beta = np.linalg.solve(h.T @ h + prior_precision, h.T @ y)
    transformed_h = h @ a
    transformed_precision = a.T @ prior_precision @ a
    new_beta = np.linalg.solve(transformed_h.T @ transformed_h + transformed_precision,
                               transformed_h.T @ y)
    err = float(np.max(np.abs(h @ beta - transformed_h @ new_beta)))
    close(err, 0.0)
    return {"max_prediction_difference_with_correct_penalty_transform": err,
            "note": "L1 sparsity penalties are not generally invariant under rotations."}


def bernoulli_kl(p: float, q: float) -> float:
    return p * math.log(p / q) + (1.0 - p) * math.log((1.0 - p) / (1.0 - q))


def thresholding_cannot_add_information() -> dict[str, Any]:
    mu0, mu1, threshold = 0.0, .7, 1.3
    raw_kl = (mu0 - mu1)**2 / 2.0  # common unit Gaussian variance
    p0, p1 = float(ndtr(threshold - mu0)), float(ndtr(threshold - mu1))
    event_kl = bernoulli_kl(p0, p1)
    require(event_kl <= raw_kl + 1e-12, "KL data processing violated")
    return {"raw_gaussian_kl": raw_kl, "threshold_event_kl": event_kl,
            "probabilities": [p0, p1]}


def exact_prequential_likelihood_ratio() -> dict[str, Any]:
    # Finite enumeration over observation paths, not Monte Carlo or a simulator.
    horizon, truth, alpha_test = 8, .2, .1
    expectations = []
    total_probability = 0.0
    crossing_probability = 0.0
    for length in range(1, horizon + 1):
        expectation = 0.0
        for path in itertools.product((0, 1), repeat=length):
            successes, ratio, probability, crossed = 0, 1.0, 1.0, False
            for t, bit in enumerate(path):
                predictor = (successes + 1.0) / (t + 2.0)
                numerator = predictor if bit else 1.0 - predictor
                denominator = truth if bit else 1.0 - truth
                ratio *= numerator / denominator
                probability *= denominator
                crossed = crossed or ratio >= 1.0 / alpha_test
                successes += bit
            expectation += probability * ratio
            if length == horizon:
                total_probability += probability
                if crossed:
                    crossing_probability += probability
        expectations.append(expectation)
    close(expectations, np.ones(horizon))
    close(total_probability, 1.0)
    require(crossing_probability <= alpha_test + 1e-12, "Crossing bound violated")
    return {"horizon": horizon, "truth": truth, "path_enumeration": 2**horizon,
            "e_process_expectations": expectations,
            "crossing_probability": crossing_probability,
            "crossing_probability_upper_bound": alpha_test,
            "scope": "One explicit predictable predictor under a correctly specified finite Bernoulli model."}


def confidence_inner_approximation_is_unsafe() -> dict[str, Any]:
    full_class_probabilities = [.90, .99]
    particles = [.99]
    full_inf, particle_min = min(full_class_probabilities), min(particles)
    require(full_inf < .95 <= particle_min, "Expected false certification example")
    return {"full_class_infimum": full_inf, "inner_subset_minimum": particle_min,
            "required_success_probability": .95}


def chance_margin_error_transfer() -> dict[str, Any]:
    eta = np.array([-1.2, -.3, .5, .9])
    mu = np.array([-.2, .3, .5, -.4])
    mean_error = np.array([.03, -.04, .05, -.02])
    log_variance_error = np.array([.10, -.07, .15, -.13])
    a, b = .05, .15
    sigma_max = float(np.max(np.exp(eta / 2)))
    z = float(norm.ppf(.95))
    margin = mu + z * np.exp(eta / 2)
    fitted = mu + mean_error + z * np.exp((eta + log_variance_error) / 2)
    maximum_error = float(np.max(np.abs(fitted - margin)))
    bound = a + z * sigma_max * math.expm1(b / 2)
    require(maximum_error <= bound + 1e-12, "Chance error transfer bound violated")
    return {"observed_max_margin_error": maximum_error, "proven_bound": bound}


def hypervolume_2d(points: np.ndarray) -> float:
    if points.size == 0:
        return 0.0
    ordered = sorted((float(p[0]), float(p[1])) for p in points)
    previous_y, area = 1.0, 0.0
    for x, y in ordered:
        if x < 1.0 and y < previous_y:
            area += (1.0 - x) * (previous_y - y)
            previous_y = y
    return area


def portfolio_hypervolume_transfer() -> dict[str, Any]:
    original = np.array([[.1, .8], [.3, .4], [.6, .2], [.8, .15], [.5, .6]])
    perturb = np.array([[.02, -.01], [-.02, .02], [.01, -.02], [-.01, .01], [.02, .0]])
    fitted = original + perturb
    epsilon, q = .02, 3
    errors = []
    for size in range(1, q + 1):
        for subset in itertools.combinations(range(len(original)), size):
            idx = list(subset)
            errors.append(abs(hypervolume_2d(original[idx]) - hypervolume_2d(fitted[idx])))
    maximum = max(errors)
    require(maximum <= 2 * q * epsilon + 1e-12, "Portfolio HV Lipschitz bound violated")
    return {"max_hv_error_across_all_subsets_size_at_most_q": maximum,
            "bound_2_q_epsilon": 2 * q * epsilon, "subset_count": len(errors)}


def single_observation_information_limit() -> dict[str, Any]:
    p0, p1 = .94, .96
    tv = abs(p0 - p1)
    error = (1.0 - tv) / 2.0
    close(error, .49)
    return {"two_success_probabilities": [p0, p1], "threshold": .95,
            "total_variation_one_observation": tv,
            "minimum_equal_prior_testing_error": error,
            "scope": "Only one informative Bernoulli design; all other designs have identical laws across the worlds."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).with_name("structural_sanity_results.json"))
    args = parser.parse_args()
    tests: list[Callable[[], dict[str, Any]]] = [
        public_walsh_orthogonality, pure_interaction_is_not_additive,
        reference_orthogonality_does_not_imply_sample_information,
        dominant_frequency_need_not_be_low, sparse_log_variance_not_sparse_variance,
        covariance_consistent_reparameterization, thresholding_cannot_add_information,
        exact_prequential_likelihood_ratio, confidence_inner_approximation_is_unsafe,
        chance_margin_error_transfer, portfolio_hypervolume_transfer,
        single_observation_information_limit,
    ]
    records = []
    for test in tests:
        try:
            records.append({"name": test.__name__, "passed": True, "details": test()})
        except Exception as exc:
            records.append({"name": test.__name__, "passed": False,
                            "error_type": type(exc).__name__, "error": str(exc)})
    result = {
        "version": "v2.0", "evidence_type": "deterministic_mathematical_fixtures_only",
        "optimizer_experiments_run": False, "external_simulators_called": False,
        "test_count": len(records), "passed_count": sum(r["passed"] for r in records),
        "all_passed": all(r["passed"] for r in records), "tests": records,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                           encoding="utf-8")
    print(f"{result['passed_count']}/{result['test_count']} mathematical fixtures passed; {args.output}")
    return 0 if result["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
