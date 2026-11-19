"""Temporary response-free probe for hybrid structural/B2J aggregation."""

from __future__ import annotations

import json
import math

import numpy as np

import b2g_reml_pbmaxt as reml
import b2h_stabilized_reml as low_dimensional
import b2j_response_free_fixtures as fixtures
import b2j_smooth_en_reml as smooth
import b2k_structural_aggregation_probe as structural


def _fit_low_dimensional(mean, variance, response, full_variance):
    if variance.shape[1] == 1:
        gamma = np.asarray([
            low_dimensional.intercept_reml_start(mean, response)
        ], dtype=np.float64)
        state = reml.restricted_state(
            mean, variance, response, gamma, full_variance)
        return {
            "pass": True,
            "gamma": gamma,
            "objective": float(state["objective"]),
            "gradient_infinity_norm": float(np.max(np.abs(
                state["gradient"]))),
        }
    starts = structural.deterministic_starts(
        mean, response, variance, full_variance)
    fit = low_dimensional.solve_stabilized_reml(
        mean,
        variance,
        response,
        starts,
        full_variance_features=full_variance,
        gradient_tolerance=1e-7,
        max_iterations=750,
        compute_curvature=False,
    )
    if not fit["pass"]:
        return {"pass": False}
    selected = fit["selected"]
    return {
        "pass": True,
        "gamma": selected["gamma"],
        "objective": float(selected["objective"]),
        "gradient_infinity_norm": float(
            selected["gradient_infinity_norm"]),
    }


def _effective_degrees_of_freedom(mean, variance, gamma):
    information = smooth.expected_information(mean, variance)
    curvature = smooth.penalty_terms(
        gamma, len(variance))["curvature_diagonal"]
    penalized = information + np.diag(curvature)
    degrees = float(np.trace(np.linalg.solve(penalized, information)))
    if not math.isfinite(degrees) or not 0.0 < degrees <= variance.shape[1]:
        raise RuntimeError("invalid B2J effective degrees of freedom")
    return degrees


def fit_hybrid(fixture):
    mean = fixture["mean_features"]
    variance = fixture["variance_features"]
    response = fixture["response"]
    full_variance = fixture["full_variance_features"]
    residual_df = len(response) - mean.shape[1]

    b2j = smooth.fit_smooth_en_reml(
        mean, variance, response, full_variance,
        compute_curvature=True)
    if not b2j["pass"]:
        return {"pass": False, "failure": "b2j"}
    b2j_gamma = b2j["selected"]["gamma"]
    b2j_objective = reml.direct_restricted_objective(
        mean, variance, response, b2j_gamma, full_variance)
    b2j_df = _effective_degrees_of_freedom(
        mean, variance, b2j_gamma)
    models = [{
        "model_id": "full_b2j",
        "pass": True,
        "gamma": b2j_gamma,
        "objective": float(b2j_objective),
        "effective_df": float(b2j_df),
        "criterion": float(
            2.0 * b2j_objective + b2j_df * math.log(residual_df)),
    }]

    for model in structural.structural_library():
        columns = np.asarray(model["columns"], dtype=np.int64)
        observed = np.ascontiguousarray(variance[:, columns])
        complete = np.ascontiguousarray(full_variance[:, columns])
        fit = _fit_low_dimensional(
            mean, observed, response, complete)
        record = {
            "model_id": model["model_id"],
            "pass": bool(fit["pass"]),
        }
        if fit["pass"]:
            gamma = np.zeros(variance.shape[1], dtype=np.float64)
            gamma[columns] = fit["gamma"]
            parameter_count = len(columns)
            record.update({
                "gamma": gamma,
                "objective": float(fit["objective"]),
                "effective_df": float(parameter_count),
                "criterion": float(
                    2.0 * fit["objective"]
                    + parameter_count * math.log(residual_df)),
                "gradient_infinity_norm": float(
                    fit["gradient_infinity_norm"]),
            })
        models.append(record)

    if not all(model["pass"] for model in models):
        return {"pass": False, "failure": "structural_model", "models": models}
    minimum = min(model["criterion"] for model in models)
    raw = np.asarray([
        math.exp(-0.5 * (model["criterion"] - minimum))
        for model in models
    ], dtype=np.float64)
    weights = raw / float(np.sum(raw))
    gamma = np.zeros(variance.shape[1], dtype=np.float64)
    for model, weight in zip(models, weights):
        model["weight"] = float(weight)
        gamma += float(weight) * model["gamma"]
    entropy = -float(np.sum(weights * np.log(weights)))
    return {
        "pass": True,
        "gamma": np.ascontiguousarray(gamma),
        "b2j_gamma": b2j_gamma,
        "models": models,
        "maximum_weight": float(np.max(weights)),
        "full_b2j_weight": float(models[0]["weight"]),
        "effective_model_count": float(math.exp(entropy)),
    }


def main():
    bundle, bank = fixtures.fixture_bank()
    if not fixtures.frozen_identity_passes(bundle, bank):
        raise RuntimeError("response-free fixture identity mismatch")
    target = bundle["variance_full"][structural.terminal_rows(bundle)]
    rows = []
    for fixture in bank:
        fit = fit_hybrid(fixture)
        record = {
            "fixture_id": fixture["fixture_id"],
            "contract": fixture["contract"],
            "family": fixture["family"],
            "operational": bool(fit["pass"]),
        }
        if fit["pass"]:
            truth = fixture["gamma"]
            aggregate = fit["gamma"]
            baseline = fit["b2j_gamma"]
            record.update({
                "aggregate_target_rmse": structural.rmse(
                    target @ aggregate, target @ truth),
                "b2j_target_rmse": structural.rmse(
                    target @ baseline, target @ truth),
                "aggregate_full_rmse": structural.rmse(
                    bundle["variance_full"] @ aggregate,
                    bundle["variance_full"] @ truth),
                "b2j_full_rmse": structural.rmse(
                    bundle["variance_full"] @ baseline,
                    bundle["variance_full"] @ truth),
                "maximum_weight": fit["maximum_weight"],
                "full_b2j_weight": fit["full_b2j_weight"],
                "effective_model_count": fit["effective_model_count"],
                "weights": {
                    model["model_id"]: model["weight"]
                    for model in fit["models"]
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
        "classification": "TEMPORARY_HYBRID_AGGREGATION_PROBE",
        "formal_random_roots_read": 0,
        "fixture_identity_pass": True,
        "model_count": 1 + len(structural.structural_library()),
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
    low_dimensional.penalty_level = lambda row_count, variance_width: 0.0
    main()
