"""Temporary response-free probe for a smooth hierarchical variance penalty."""

from __future__ import annotations

import json
import math

import numpy as np

import b2j_response_free_fixtures as fixtures
import b2j_smooth_en_reml as smooth
import b2k_structural_aggregation_probe as structural


DIMENSION = 5
INTERACTIONS = tuple(
    (left, right, structural.interaction_column(left, right))
    for left in range(DIMENSION)
    for right in range(left + 1, DIMENSION)
)


def hierarchical_penalty_terms(gamma, row_count):
    gamma = np.asarray(gamma, dtype=np.float64)
    if gamma.ndim != 1 or len(gamma) != 21 or not np.all(np.isfinite(gamma)):
        raise ValueError("gamma must be a finite 21-vector")
    constants = smooth.penalty_constants(row_count, len(gamma))
    tau = constants["tau"]
    level = constants["level"]
    alpha = constants["elastic_fraction"]
    values = gamma[1:]
    grouped_objective = 0.0
    grouped_gradient = np.zeros_like(gamma)
    grouped_curvature = np.zeros_like(gamma)

    def add_group(columns, multiplier):
        nonlocal grouped_objective
        index = np.asarray(columns, dtype=np.int64)
        coefficients = gamma[index]
        root = float(math.sqrt(
            float(coefficients @ coefficients) + tau * tau))
        grouped_objective += multiplier * (root - tau)
        grouped_gradient[index] += multiplier * coefficients / root
        grouped_curvature[index] += multiplier * (
            1.0 / root - coefficients * coefficients / (root ** 3))

    for coordinate in range(DIMENSION):
        main = (1 + coordinate, 6 + coordinate)
        incident = tuple(
            column for left, right, column in INTERACTIONS
            if coordinate in (left, right)
        )
        add_group(main + incident, 0.5)
        add_group(main, 0.5)

    objective = level * (
        alpha * grouped_objective
        + 0.5 * (1.0 - alpha) * float(values @ values))
    gradient = level * (
        alpha * grouped_gradient + (1.0 - alpha) * gamma)
    gradient[0] = 0.0
    curvature = level * (
        alpha * grouped_curvature + (1.0 - alpha))
    curvature[0] = 0.0
    return {
        **constants,
        "objective": float(objective),
        "gradient": np.ascontiguousarray(gradient),
        "curvature_diagonal": np.ascontiguousarray(curvature),
    }


def penalty_identity_checks():
    zero = np.zeros(21, dtype=np.float64)
    baseline_zero = smooth.penalty_terms(zero, 150)
    grouped_zero = hierarchical_penalty_terms(zero, 150)
    checks = {
        "zero_objective": grouped_zero["objective"] == 0.0,
        "zero_gradient": bool(np.all(grouped_zero["gradient"] == 0.0)),
        "zero_curvature_matches_b2j": bool(np.allclose(
            grouped_zero["curvature_diagonal"],
            baseline_zero["curvature_diagonal"],
            rtol=0.0, atol=1e-12)),
    }
    singleton_ratios = []
    for column in range(1, 21):
        value = np.zeros(21, dtype=np.float64)
        value[column] = 1000.0
        grouped = hierarchical_penalty_terms(value, 150)["objective"]
        baseline = smooth.penalty_terms(value, 150)["objective"]
        singleton_ratios.append(grouped / baseline)
    checks["large_singleton_ratio_max_error"] = float(np.max(np.abs(
        np.asarray(singleton_ratios) - 1.0)))
    checks["large_singleton_scaling"] = bool(
        checks["large_singleton_ratio_max_error"] <= 1e-4)
    return checks


def main():
    bundle, bank = fixtures.fixture_bank()
    if not fixtures.frozen_identity_passes(bundle, bank):
        raise RuntimeError("response-free fixture identity mismatch")
    target = bundle["variance_full"][structural.terminal_rows(bundle)]
    original_penalty = smooth.penalty_terms
    rows = []
    for fixture in bank:
        smooth.penalty_terms = original_penalty
        baseline = smooth.fit_smooth_en_reml(
            fixture["mean_features"],
            fixture["variance_features"],
            fixture["response"],
            fixture["full_variance_features"],
            compute_curvature=True,
        )
        smooth.penalty_terms = hierarchical_penalty_terms
        grouped = smooth.fit_smooth_en_reml(
            fixture["mean_features"],
            fixture["variance_features"],
            fixture["response"],
            fixture["full_variance_features"],
            compute_curvature=True,
        )
        smooth.penalty_terms = original_penalty
        record = {
            "fixture_id": fixture["fixture_id"],
            "contract": fixture["contract"],
            "family": fixture["family"],
            "b2j_operational": bool(baseline["pass"]),
            "hierarchical_operational": bool(grouped["pass"]),
        }
        if baseline["pass"] and grouped["pass"]:
            truth = fixture["gamma"]
            baseline_gamma = baseline["selected"]["gamma"]
            grouped_gamma = grouped["selected"]["gamma"]
            record.update({
                "b2j_target_rmse": structural.rmse(
                    target @ baseline_gamma, target @ truth),
                "hierarchical_target_rmse": structural.rmse(
                    target @ grouped_gamma, target @ truth),
                "b2j_full_rmse": structural.rmse(
                    bundle["variance_full"] @ baseline_gamma,
                    bundle["variance_full"] @ truth),
                "hierarchical_full_rmse": structural.rmse(
                    bundle["variance_full"] @ grouped_gamma,
                    bundle["variance_full"] @ truth),
                "b2j_penalty": float(
                    baseline["selected"]["penalty_value"]),
                "hierarchical_penalty": float(
                    grouped["selected"]["penalty_value"]),
            })
        rows.append(record)
    smooth.penalty_terms = original_penalty
    operational = [
        row for row in rows
        if row["b2j_operational"] and row["hierarchical_operational"]
    ]
    target_ratios = [
        row["hierarchical_target_rmse"] / row["b2j_target_rmse"]
        for row in operational
    ]
    full_ratios = [
        row["hierarchical_full_rmse"] / row["b2j_full_rmse"]
        for row in operational
    ]
    print(json.dumps({
        "classification": "TEMPORARY_HIERARCHICAL_PENALTY_PROBE",
        "formal_random_roots_read": 0,
        "fixture_identity_pass": True,
        "penalty_identity_checks": penalty_identity_checks(),
        "operational_fixtures": len(operational),
        "fixture_count": len(rows),
        "target_wins_vs_b2j": sum(value < 1.0 for value in target_ratios),
        "target_ratio_minimum": float(min(target_ratios)),
        "target_ratio_median": float(np.median(target_ratios)),
        "target_ratio_maximum": float(max(target_ratios)),
        "full_wins_vs_b2j": sum(value < 1.0 for value in full_ratios),
        "full_ratio_minimum": float(min(full_ratios)),
        "full_ratio_median": float(np.median(full_ratios)),
        "full_ratio_maximum": float(max(full_ratios)),
        "rows": rows,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
