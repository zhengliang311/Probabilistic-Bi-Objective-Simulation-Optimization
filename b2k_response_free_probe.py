"""Temporary response-free probe for shrinkage-bias corrections."""

from __future__ import annotations

import json
import math

import numpy as np

import b2h_fresh_calibration as terminal
import b2h_response_free_fixtures as fixtures
import b2j_smooth_en_reml as smooth


def rmse(value, target):
    delta = np.asarray(value) - np.asarray(target)
    return float(math.sqrt(float(np.mean(delta * delta))))


def profile_rows(bundle):
    rows = []
    for key in terminal.PROFILE_KEYS:
        match = np.flatnonzero(np.all(bundle["universe"] == key, axis=1))
        if len(match) != 1:
            raise RuntimeError("terminal profile is not unique")
        rows.append(int(match[0]))
    return bundle["variance_full"][np.asarray(rows, dtype=np.int64)]


def unpenalized_score(mean, variance, response, full_variance, gamma):
    state = smooth.restricted_state(
        mean, variance, response, gamma, full_variance)
    penalty = smooth.penalty_terms(gamma, len(response))
    return state["gradient"] - penalty["gradient"]


def candidate_record(name, gamma, truth, target, full, mean, variance,
                     response):
    gamma = np.asarray(gamma, dtype=np.float64)
    support = full @ gamma
    in_support = bool(
        np.min(support) >= -20.0 and np.max(support) <= 8.0)
    record = {
        "method": name,
        "in_support": in_support,
        "support_minimum": float(np.min(support)),
        "support_maximum": float(np.max(support)),
        "full_rmse": rmse(full @ gamma, full @ truth),
        "target_rmse": rmse(target @ gamma, target @ truth),
    }
    if in_support:
        record["unpenalized_score_inf"] = float(np.max(np.abs(
            unpenalized_score(
                mean, variance, response, full, gamma))))
    else:
        record["unpenalized_score_inf"] = None
    return record


def solve_or_none(matrix, vector):
    matrix = 0.5 * (matrix + matrix.T)
    eigenvalues = np.linalg.eigvalsh(matrix)
    if float(eigenvalues[0]) <= 1e-10:
        return None, eigenvalues
    return np.linalg.solve(matrix, vector), eigenvalues


def main():
    bundle, bank = fixtures.fixture_bank()
    target = profile_rows(bundle)
    records = []
    for fixture in bank:
        mean = fixture["mean_features"]
        variance = fixture["variance_features"]
        response = fixture["response"]
        full = fixture["full_variance_features"]
        truth = fixture["gamma"]
        fit = smooth.fit_smooth_en_reml(
            mean, variance, response, full, compute_curvature=True)
        if not fit["pass"]:
            raise RuntimeError(f"baseline failed: {fixture['fixture_id']}")
        selected = fit["selected"]
        gamma = selected["gamma"]
        penalty = smooth.penalty_terms(gamma, len(response))
        gradient = penalty["gradient"]
        expected = smooth.expected_information(mean, variance)
        penalized_expected = smooth.penalized_expected_information(
            mean, variance)
        penalized_observed = selected["penalized_observed_hessian"]
        unpenalized_observed = (
            penalized_observed
            - np.diag(penalty["curvature_diagonal"]))

        candidates = [("b2j", gamma)]
        for name, matrix in (
                ("one_step_penalized_expected", penalized_expected),
                ("one_step_penalized_observed", penalized_observed),
                ("one_step_unpenalized_expected", expected),
                ("one_step_unpenalized_observed", unpenalized_observed)):
            correction, eigenvalues = solve_or_none(matrix, gradient)
            if correction is None:
                records.append({
                    "fixture_id": fixture["fixture_id"],
                    "contract": fixture["contract"],
                    "family": fixture["family"],
                    "method": name,
                    "operational": False,
                    "minimum_information_eigenvalue": float(eigenvalues[0]),
                })
            else:
                candidates.append((name, gamma + correction))

        for name, candidate in candidates:
            record = candidate_record(
                name, candidate, truth, target, full,
                mean, variance, response)
            record.update({
                "fixture_id": fixture["fixture_id"],
                "contract": fixture["contract"],
                "family": fixture["family"],
                "operational": True,
            })
            records.append(record)

    methods = sorted(set(row["method"] for row in records))
    summaries = []
    baseline = {
        row["fixture_id"]: row for row in records
        if row["method"] == "b2j" and row["operational"]}
    for method in methods:
        subset = [
            row for row in records
            if row["method"] == method and row["operational"]]
        ratios = [
            row["target_rmse"] / baseline[row["fixture_id"]]["target_rmse"]
            for row in subset if row["method"] != "b2j"]
        summaries.append({
            "method": method,
            "operational_fixtures": len(subset),
            "support_passes": sum(row["in_support"] for row in subset),
            "target_wins_vs_b2j": (
                None if method == "b2j"
                else sum(value < 1.0 for value in ratios)),
            "target_ratio_minimum": (
                None if not ratios else float(min(ratios))),
            "target_ratio_median": (
                None if not ratios else float(np.median(ratios))),
            "target_ratio_maximum": (
                None if not ratios else float(max(ratios))),
            "median_target_rmse": float(np.median([
                row["target_rmse"] for row in subset])),
            "median_full_rmse": float(np.median([
                row["full_rmse"] for row in subset])),
            "median_unpenalized_score_inf": float(np.median([
                row["unpenalized_score_inf"] for row in subset
                if row["unpenalized_score_inf"] is not None])),
        })
    print(json.dumps({
        "classification": "TEMPORARY_RESPONSE_FREE_PROBE",
        "formal_random_roots_read": 0,
        "fixture_count": len(bank),
        "target_rank": int(np.linalg.matrix_rank(target)),
        "summaries": summaries,
        "records": records,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
