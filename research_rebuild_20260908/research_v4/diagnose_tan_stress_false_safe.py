"""Retrospective quantile-margin decomposition on saved stress responses.

Evaluator moments and scales enter only counterfactual diagnoses, never a fit
or pre-response prediction. The sequential substitutions are descriptive and
their counts are not additive causal effects.
"""

import argparse
from collections import defaultdict
import json
from math import log, sqrt
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from .analyze_tan_stress_prequential import _read_stress_arm
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import write_json


ALPHA = .05
GAUSSIAN_CUTOFF = ndtri(ALPHA)
EXPONENTIAL_CUTOFF = 1 + log(ALPHA)


def _fit_prefix(rows, index, design, domain):
    prefix = rows[:index]
    old_designs = [point for point, _, _ in prefix]
    fitted = fit_constraint_risk(
        np.asarray([domain.normalize(point) for point in old_designs]),
        old_designs, np.asarray([g for _, g, _ in prefix]),
        residual=False, heteroscedastic=False).predict(
            np.asarray([domain.normalize(design)]))
    return (float(fitted["mean"][0]),
            sqrt(float(fitted["noise_variance"][0])),
            float(fitted["latent_variance"][0]))


def diagnose_arm(result):
    benchmark, protocol, rows = _read_stress_arm(result["source"])
    if (protocol["problem"], protocol["seed"], protocol["regime"]) != (
            result["problem"], result["seed"], result["regime"]):
        raise ValueError("prediction and physical response arms differ")
    shape_cutoff = (GAUSSIAN_CUTOFF if benchmark.regime == "heteroscedastic_gaussian"
                    else EXPONENTIAL_CUTOFF)
    records = []
    for test in result["predictions"]:
        index = test["call"] - 1
        design = tuple(test["design"])
        if index < 128 or rows[index][0] != design or rows[index][1] != test["g"]:
            raise ValueError("prediction is not matched to the physical response")
        mean, fitted_scale, latent_variance = _fit_prefix(
            rows, index, design, benchmark.domain)
        original_q = (float(ndtr((GAUSSIAN_CUTOFF * fitted_scale - mean) /
                                 sqrt(latent_variance))) if latent_variance > 0
                      else float(mean <= GAUSSIAN_CUTOFF * fitted_scale))
        if abs(original_q - test["predictions"]["continuous_g_posterior_feasibility"]) > 1e-8:
            raise ValueError("reconstructed working posterior differs from saved prediction")
        true_mean = benchmark.mean_response(design)[2]
        true_scale = benchmark.noise_scale(design)
        true_safe = test["true_chance_feasible"]
        if true_safe != (true_mean <= shape_cutoff * true_scale):
            raise ValueError("analytic chance boundary disagrees with evaluator moments")
        margins = {
            "fitted_gaussian": mean - GAUSSIAN_CUTOFF * fitted_scale,
            "true_scale_gaussian": mean - GAUSSIAN_CUTOFF * true_scale,
            "true_scale_true_shape": mean - shape_cutoff * true_scale,
            "true_moments_true_shape": true_mean - shape_cutoff * true_scale,
        }
        records.append({
            "problem": protocol["problem"], "seed": protocol["seed"],
            "regime": protocol["regime"], "call": test["call"],
            "design": list(design), "true_safe": true_safe,
            "true_violation_probability": test["true_violation_probability"],
            "fitted_mean": mean, "true_mean": true_mean,
            "fitted_scale": fitted_scale, "true_scale": true_scale,
            "latent_variance": latent_variance,
            "oracle_gaussian_moment_probability": float(ndtr(true_mean / true_scale)),
            "margins": margins,
        })
    if len(records) != result["first_visit_tests"]:
        raise ValueError("not all first-visit predictions were reconstructed")
    return records


def _summary(records):
    stages = next(iter(records))["margins"]
    classifications = {}
    for stage in stages:
        predicted_safe = [row["margins"][stage] <= 0 for row in records]
        classifications[stage] = {
            "false_safe": int(sum(safe and not row["true_safe"]
                                  for row, safe in zip(records, predicted_safe))),
            "false_excluded": int(sum(not safe and row["true_safe"]
                                      for row, safe in zip(records, predicted_safe))),
        }
    fitted_bad = [row for row in records if not row["true_safe"] and
                  row["margins"]["fitted_gaussian"] <= 0]
    mean_errors = np.asarray([row["fitted_mean"] - row["true_mean"] for row in records])
    scale_ratios = np.asarray([row["fitted_scale"] / row["true_scale"] for row in records])
    moment_bad = int(sum(not row["true_safe"] and
                         row["oracle_gaussian_moment_probability"] <= ALPHA
                         for row in records))
    return {"first_visit_tests": len(records),
            "true_unsafe": int(sum(not row["true_safe"] for row in records)),
            "classifications": classifications,
            "original_false_safe_risk_above_.10": int(sum(
                row["true_violation_probability"] > .10 for row in fitted_bad)),
            "mean_error_mean": float(mean_errors.mean()),
            "mean_error_rmse": float(np.sqrt(np.mean(mean_errors ** 2))),
            "scale_ratio_median": float(np.median(scale_ratios)),
            "scale_ratio_range": [float(scale_ratios.min()), float(scale_ratios.max())],
            "oracle_gaussian_moment_false_safe": moment_bad}


def diagnose(paths):
    arms = [json.loads(Path(path).read_text(encoding="utf-8")) for path in paths]
    groups = defaultdict(list)
    records = []
    for arm in arms:
        fresh = diagnose_arm(arm)
        records.extend(fresh)
        groups[arm["regime"]].extend(fresh)
    if len(arms) != 12 or len(records) != 1158 or len(groups) != 2:
        raise ValueError("expected all 12 original fixed-sequence stress arms")
    return {"new_physical_responses": 0,
            "saved_physical_responses_reused": 3084,
            "by_regime": {regime: _summary(group) for regime, group in groups.items()},
            "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs="+", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = diagnose(args.inputs)
    write_json(args.output, result)
    print(json.dumps({"output": str(args.output), "by_regime": result["by_regime"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
