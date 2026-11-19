"""Temporary response-free probe for two-stage smooth adaptive EN REML."""

from __future__ import annotations

import json
import math

import numpy as np

import b2j_response_free_fixtures as fixtures
import b2j_smooth_en_reml as smooth
import b2k_structural_aggregation_probe as structural


def adaptive_weights(pilot_gamma, row_count):
    pilot = np.asarray(pilot_gamma, dtype=np.float64)
    if pilot.shape != (21,) or not np.all(np.isfinite(pilot)):
        raise ValueError("pilot gamma must be a finite 21-vector")
    tau = smooth.penalty_constants(row_count, len(pilot))["tau"]
    weights = np.ones_like(pilot)
    weights[1:] = tau / np.sqrt(pilot[1:] * pilot[1:] + tau * tau)
    return np.ascontiguousarray(weights)


def make_adaptive_penalty(pilot_gamma, row_count):
    weights = adaptive_weights(pilot_gamma, row_count)

    def penalty_terms(gamma, current_row_count):
        gamma = np.asarray(gamma, dtype=np.float64)
        if (gamma.shape != (21,) or not np.all(np.isfinite(gamma))
                or int(current_row_count) != int(row_count)):
            raise ValueError("adaptive penalty input is invalid")
        constants = smooth.penalty_constants(current_row_count, len(gamma))
        tau = constants["tau"]
        level = constants["level"]
        alpha = constants["elastic_fraction"]
        values = gamma[1:]
        slope_weights = weights[1:]
        roots = np.sqrt(values * values + tau * tau)
        objective = level * float(np.sum(
            alpha * slope_weights * (roots - tau)
            + 0.5 * (1.0 - alpha) * values * values))
        gradient = np.zeros_like(gamma)
        gradient[1:] = level * (
            alpha * slope_weights * values / roots
            + (1.0 - alpha) * values)
        curvature = np.zeros_like(gamma)
        curvature[1:] = level * (
            alpha * slope_weights * tau * tau / (roots ** 3)
            + (1.0 - alpha))
        return {
            **constants,
            "objective": float(objective),
            "gradient": np.ascontiguousarray(gradient),
            "curvature_diagonal": np.ascontiguousarray(curvature),
        }

    return penalty_terms, weights


def main():
    bundle, bank = fixtures.fixture_bank()
    if not fixtures.frozen_identity_passes(bundle, bank):
        raise RuntimeError("response-free fixture identity mismatch")
    target = bundle["variance_full"][structural.terminal_rows(bundle)]
    original_penalty = smooth.penalty_terms
    rows = []
    for fixture in bank:
        smooth.penalty_terms = original_penalty
        pilot = smooth.fit_smooth_en_reml(
            fixture["mean_features"],
            fixture["variance_features"],
            fixture["response"],
            fixture["full_variance_features"],
            compute_curvature=True,
        )
        record = {
            "fixture_id": fixture["fixture_id"],
            "contract": fixture["contract"],
            "family": fixture["family"],
            "b2j_operational": bool(pilot["pass"]),
            "adaptive_operational": False,
        }
        if pilot["pass"]:
            pilot_gamma = pilot["selected"]["gamma"]
            adaptive_penalty, weights = make_adaptive_penalty(
                pilot_gamma, len(fixture["response"]))
            smooth.penalty_terms = adaptive_penalty
            adaptive = smooth.fit_smooth_en_reml(
                fixture["mean_features"],
                fixture["variance_features"],
                fixture["response"],
                fixture["full_variance_features"],
                original_gamma=pilot_gamma,
                compute_curvature=True,
            )
            record["adaptive_operational"] = bool(adaptive["pass"])
            if adaptive["pass"]:
                truth = fixture["gamma"]
                adaptive_gamma = adaptive["selected"]["gamma"]
                record.update({
                    "b2j_target_rmse": structural.rmse(
                        target @ pilot_gamma, target @ truth),
                    "adaptive_target_rmse": structural.rmse(
                        target @ adaptive_gamma, target @ truth),
                    "b2j_full_rmse": structural.rmse(
                        bundle["variance_full"] @ pilot_gamma,
                        bundle["variance_full"] @ truth),
                    "adaptive_full_rmse": structural.rmse(
                        bundle["variance_full"] @ adaptive_gamma,
                        bundle["variance_full"] @ truth),
                    "weight_minimum": float(np.min(weights[1:])),
                    "weight_median": float(np.median(weights[1:])),
                    "weight_maximum": float(np.max(weights[1:])),
                })
        smooth.penalty_terms = original_penalty
        rows.append(record)
    operational = [
        row for row in rows
        if row["b2j_operational"] and row["adaptive_operational"]
    ]
    target_ratios = [
        row["adaptive_target_rmse"] / row["b2j_target_rmse"]
        for row in operational
    ]
    full_ratios = [
        row["adaptive_full_rmse"] / row["b2j_full_rmse"]
        for row in operational
    ]
    print(json.dumps({
        "classification": "TEMPORARY_SMOOTH_ADAPTIVE_EN_PROBE",
        "formal_random_roots_read": 0,
        "fixture_identity_pass": True,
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
