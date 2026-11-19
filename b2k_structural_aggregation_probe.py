"""Temporary response-free probe for structural variance-model aggregation."""

from __future__ import annotations

import json
import math

import numpy as np

import b2g_reml_pbmaxt as reml
import b2h_fresh_calibration as terminal
import b2h_stabilized_reml as stabilized
import b2j_response_free_fixtures as fixtures
import b2j_smooth_en_reml as smooth


def rmse(value, target):
    delta = np.asarray(value) - np.asarray(target)
    return float(math.sqrt(float(np.mean(delta * delta))))


def terminal_rows(bundle):
    rows = []
    for key in terminal.PROFILE_KEYS:
        match = np.flatnonzero(np.all(bundle["universe"] == key, axis=1))
        if len(match) != 1:
            raise RuntimeError("terminal profile is not unique")
        rows.append(int(match[0]))
    return np.asarray(rows, dtype=np.int64)


def interaction_column(left, right):
    if not 0 <= left < right < 5:
        raise ValueError("interaction coordinates are invalid")
    column = 11
    for first in range(5):
        for second in range(first + 1, 5):
            if (first, second) == (left, right):
                return column
            column += 1
    raise AssertionError("interaction column is missing")


def structural_library():
    models = [{"model_id": "pooled", "columns": (0,)}]
    for coordinate in range(5):
        models.append({
            "model_id": f"single_{coordinate + 1}",
            "columns": (0, 1 + coordinate, 6 + coordinate),
        })
    for left in range(5):
        for right in range(left + 1, 5):
            models.append({
                "model_id": f"pair_{left + 1}_{right + 1}",
                "columns": (
                    0,
                    1 + left,
                    1 + right,
                    6 + left,
                    6 + right,
                    interaction_column(left, right),
                ),
            })
    return models


def deterministic_starts(mean, response, variance, full_variance):
    intercept = stabilized.intercept_reml_start(mean, response)
    base = np.zeros(variance.shape[1], dtype=np.float64)
    base[0] = intercept
    if variance.shape[1] == 1:
        return [base]
    direction = np.zeros_like(base)
    direction[1:] = 1.0
    amplitude = float(np.max(np.abs(full_variance @ direction)))
    if not math.isfinite(amplitude) or amplitude <= 0.0:
        raise RuntimeError("invalid structural start direction")
    direction *= 0.05 / amplitude
    return [base, base + direction, base - direction]


def fit_library(fixture):
    mean = fixture["mean_features"]
    response = fixture["response"]
    variance = fixture["variance_features"]
    full_variance = fixture["full_variance_features"]
    residual_df = len(response) - mean.shape[1]
    if residual_df <= 0:
        raise RuntimeError("invalid residual degrees of freedom")
    records = []
    for model in structural_library():
        columns = np.asarray(model["columns"], dtype=np.int64)
        observed = np.ascontiguousarray(variance[:, columns])
        complete = np.ascontiguousarray(full_variance[:, columns])
        fit = reml.solve_reml(
            mean,
            observed,
            response,
            deterministic_starts(mean, response, observed, complete),
            full_variance_features=complete,
            gradient_tolerance=5e-8,
            max_iterations=500,
            compute_covariance=True,
        )
        record = {
            "model_id": model["model_id"],
            "columns": model["columns"],
            "pass": bool(fit["pass"]),
        }
        if fit["pass"]:
            selected = fit["selected"]
            gamma = np.zeros(variance.shape[1], dtype=np.float64)
            gamma[columns] = selected["gamma"]
            parameter_count = len(columns)
            criterion = (
                2.0 * float(selected["objective"])
                + parameter_count * math.log(residual_df)
            )
            record.update({
                "objective": float(selected["objective"]),
                "parameter_count": parameter_count,
                "bic_reml": float(criterion),
                "gamma": gamma,
                "gradient_infinity_norm": float(
                    selected["gradient_infinity_norm"]),
                "hessian_minimum_eigenvalue": float(np.min(
                    selected["hessian_eigenvalues"])),
            })
        records.append(record)
    passed = [record for record in records if record["pass"]]
    if not passed:
        return {"pass": False, "models": records}
    minimum = min(record["bic_reml"] for record in passed)
    raw = np.asarray([
        math.exp(-0.5 * (record["bic_reml"] - minimum))
        for record in passed
    ], dtype=np.float64)
    weights = raw / float(np.sum(raw))
    gamma = np.zeros(variance.shape[1], dtype=np.float64)
    for record, weight in zip(passed, weights):
        record["weight"] = float(weight)
        gamma += float(weight) * record["gamma"]
    for record in records:
        if not record["pass"]:
            record["weight"] = 0.0
    entropy = -float(np.sum(weights * np.log(weights)))
    return {
        "pass": len(passed) == len(records),
        "gamma": np.ascontiguousarray(gamma),
        "models": records,
        "maximum_weight": float(np.max(weights)),
        "effective_model_count": float(math.exp(entropy)),
    }


def main():
    bundle, bank = fixtures.fixture_bank()
    if not fixtures.frozen_identity_passes(bundle, bank):
        raise RuntimeError("response-free fixture identity mismatch")
    target = bundle["variance_full"][terminal_rows(bundle)]
    rows = []
    for fixture in bank:
        baseline = smooth.fit_smooth_en_reml(
            fixture["mean_features"],
            fixture["variance_features"],
            fixture["response"],
            fixture["full_variance_features"],
            compute_curvature=True,
        )
        if not baseline["pass"]:
            raise RuntimeError(
                f"B2J baseline failed: {fixture['fixture_id']}")
        aggregation = fit_library(fixture)
        truth = fixture["gamma"]
        baseline_gamma = baseline["selected"]["gamma"]
        record = {
            "fixture_id": fixture["fixture_id"],
            "contract": fixture["contract"],
            "family": fixture["family"],
            "operational": bool(aggregation["pass"]),
            "fitted_models": sum(
                model["pass"] for model in aggregation["models"]),
            "library_size": len(aggregation["models"]),
            "b2j_target_rmse": rmse(
                target @ baseline_gamma, target @ truth),
            "b2j_full_rmse": rmse(
                bundle["variance_full"] @ baseline_gamma,
                bundle["variance_full"] @ truth),
        }
        if aggregation["pass"]:
            gamma = aggregation["gamma"]
            record.update({
                "aggregate_target_rmse": rmse(
                    target @ gamma, target @ truth),
                "aggregate_full_rmse": rmse(
                    bundle["variance_full"] @ gamma,
                    bundle["variance_full"] @ truth),
                "maximum_weight": aggregation["maximum_weight"],
                "effective_model_count": (
                    aggregation["effective_model_count"]),
                "weights": {
                    model["model_id"]: model["weight"]
                    for model in aggregation["models"]
                },
            })
        rows.append(record)

    operational = [row for row in rows if row["operational"]]
    target_ratios = [
        row["aggregate_target_rmse"] / row["b2j_target_rmse"]
        for row in operational
    ]
    full_ratios = [
        row["aggregate_full_rmse"] / row["b2j_full_rmse"]
        for row in operational
    ]
    print(json.dumps({
        "classification": "TEMPORARY_STRUCTURAL_AGGREGATION_PROBE",
        "formal_random_roots_read": 0,
        "fixture_identity_pass": True,
        "library_size": len(structural_library()),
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
