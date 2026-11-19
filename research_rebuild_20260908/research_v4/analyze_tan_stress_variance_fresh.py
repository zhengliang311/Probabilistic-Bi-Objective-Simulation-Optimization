"""Three-model pre-response comparison on fresh fixed Tan stress paths."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from .analyze_tan_prequential_constraint_risk import _scores
from .analyze_tan_stress_prequential import (
    _feasibility_scores, _group_events, _predict, _read_stress_arm)
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import write_json
from .risk_model import fit_risk


def _predict_heteroscedastic(rows, index, design, domain):
    prefix = rows[:index]
    designs = [point for point, _, _ in prefix]
    fit = fit_constraint_risk(
        np.asarray([domain.normalize(point) for point in designs]),
        designs, np.asarray([g for _, g, _ in prefix]),
        residual=False, heteroscedastic=True)
    if fit.diagnostics["training_replicates"] != index:
        raise ValueError("heteroscedastic fit includes a response outside its prefix")
    prediction = fit.predict(np.asarray([domain.normalize(design)]))
    mean = float(prediction["mean"][0])
    scale = float(np.sqrt(prediction["noise_variance"][0]))
    variance = float(prediction["latent_variance"][0])
    cutoff = ndtri(.05) * scale
    q = (float(ndtr((cutoff - mean) / np.sqrt(variance))) if variance > 0
         else float(mean <= cutoff))
    return {"continuous_g_heteroscedastic": float(prediction["probability"][0]),
            "heteroscedastic_posterior_feasibility": q,
            "heteroscedastic_mean": mean, "heteroscedastic_noise_scale": scale,
            "heteroscedastic_latent_variance": variance}


def _safe_brier(records, name):
    q = np.asarray([row["predictions"][name] for row in records])
    labels = np.asarray([row["true_chance_feasible"] for row in records])
    return float(np.mean((q - labels) ** 2))


def analyze_arm(source):
    benchmark, protocol, rows = _read_stress_arm(source)
    if protocol.get("source_rule") != "feasible":
        raise ValueError("fresh comparison requires the prespecified feasible paths")
    x, counts, events = _group_events(rows[:128], benchmark.domain)
    amplitude = fit_risk(x, counts, events, residual=False).diagnostics[
        "selected_feature_amplitude"]
    seen = {point for point, _, _ in rows[:128]}
    tests = []
    for index in range(128, len(rows)):
        design, g, event = rows[index]
        if design not in seen:
            predictions = _predict(rows, index, design, amplitude, benchmark.domain)
            predictions.update(_predict_heteroscedastic(
                rows, index, design, benchmark.domain))
            tests.append({"call": index + 1, "design": list(design),
                          "g": g, "event": event, "predictions": predictions})
        seen.add(design)
    # Analytic truth is evaluator-only, after every pre-response fit and prediction.
    for test in tests:
        probability = benchmark.violation_probability(test["design"])
        test["true_violation_probability"] = probability
        test["true_chance_feasible"] = probability <= .05
        test["chance_boundary"] = .025 <= probability <= .10
    models = ("event_probit", "continuous_g_gaussian",
              "continuous_g_heteroscedastic")
    decisions = ("event_probit_posterior_feasibility",
                 "continuous_g_posterior_feasibility",
                 "heteroscedastic_posterior_feasibility")
    return {"problem": protocol["problem"], "seed": protocol["seed"],
            "regime": protocol["regime"], "source_rule": "feasible",
            "source": str(source), "new_physical_responses": len(rows),
            "first_visit_tests": len(tests),
            "feature_amplitude_from_initialization": amplitude,
            "models": {name: {"all": _scores(tests, name),
                              "chance_boundary": _scores(tests, name, boundary=True)}
                       for name in models},
            "posterior_feasibility": {
                name: {"all": _feasibility_scores(tests, name),
                       "chance_boundary": _feasibility_scores(tests, name, boundary=True),
                       "safe_label_brier": _safe_brier(tests, name)}
                for name in decisions},
            "predictions": tests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = analyze_arm(args.input)
    write_json(args.output, result)
    print(json.dumps({"output": str(args.output), "first_visit_tests":
                      result["first_visit_tests"], "physical_responses":
                      result["new_physical_responses"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
