"""Saved-response prequential development check of an empirical G upper tail.

The existing first-visit G1 predictions are read, never refitted.  Analytic
benchmark quantities are attached only after every tail prediction is fixed.
No simulator is called here.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtri

from .analyze_tan_stress_prequential import _read_stress_arm
from .constraint_tail_risk import (
    append_prequential_residual, initial_oof_standardized_residuals, tail_predict)
from .fixed_search import write_json


ALPHA = .05
MODELS = {
    "B": ("event_probit", "event_probit_posterior_feasibility"),
    "G0": ("continuous_g_gaussian", "continuous_g_posterior_feasibility"),
    "G1": ("continuous_g_heteroscedastic", "heteroscedastic_posterior_feasibility"),
    "tail": ("tail_event_probability", None),
}


def replay_predictions(saved_records, initial_residuals):
    """Predict, then add only this first-visit response's standardized residual.

    Truth labels in saved_records are deliberately never read in this function.
    """
    residuals = np.asarray(initial_residuals, dtype=float)
    predictions = []
    for record in saved_records:
        old = record["predictions"]
        mean = float(old["heteroscedastic_mean"])
        scale = float(old["heteroscedastic_noise_scale"])
        tail = tail_predict(mean, scale, residuals)
        predictions.append({
            "call": int(record["call"]), "design": list(record["design"]),
            "g": float(record["g"]), "event": int(record["event"]),
            "predictions": {
                **old,
                "tail_event_probability": float(tail["event_probability"]),
                "tail_quantile_95": float(tail["quantile_95"]),
                "tail_residual_quantile_95": float(tail["residual_quantile_95"]),
                "tail_residual_count": int(tail["residual_count"]),
                "g1_quantile_95": mean + ndtri(1 - ALPHA) * scale,
            },
        })
        residuals = append_prequential_residual(residuals, record["g"], mean, scale)
    return predictions


def _summarize(records):
    if not records:
        return None
    observed = np.asarray([row["event"] for row in records], dtype=float)
    true_safe = np.asarray([row["true_chance_feasible"] for row in records], dtype=bool)
    true_risk = np.asarray([row["true_violation_probability"] for row in records])
    true_q95 = np.asarray([row["true_quantile_95"] for row in records])
    models = {}
    for label, (probability_name, feasibility_name) in MODELS.items():
        probability = np.asarray([row["predictions"][probability_name] for row in records])
        clipped = np.clip(probability, 1e-15, 1 - 1e-15)
        predicted_safe = np.asarray([
            row["predictions"]["tail_quantile_95"] <= 0 if label == "tail"
            else row["predictions"][feasibility_name] >= .5 for row in records], dtype=bool)
        loss = -(observed * np.log(clipped) + (1 - observed) * np.log1p(-clipped))
        model = {
            "false_safe": int(np.sum(predicted_safe & ~true_safe)),
            "severe_false_safe": int(np.sum(predicted_safe & (true_risk > .10))),
            "true_safe_covered": int(np.sum(predicted_safe & true_safe)),
            "predicted_safe": int(predicted_safe.sum()),
            "event_log_loss": float(loss.mean()),
        }
        if label in ("G1", "tail"):
            qname = "g1_quantile_95" if label == "G1" else "tail_quantile_95"
            error = np.asarray([row["predictions"][qname] for row in records]) - true_q95
            model.update(quantile_95_mae=float(np.mean(np.abs(error))),
                         quantile_95_bias=float(np.mean(error)))
        if label == "tail":
            smoothed_event_safe = probability <= ALPHA
            model["quantile_event_decision_disagreements"] = int(np.sum(
                predicted_safe != smoothed_event_safe))
        models[label] = model
    return {"first_visits": len(records), "true_safe": int(true_safe.sum()),
            "true_unsafe": int((~true_safe).sum()), "models": models}


def analyze_arm(path):
    saved = json.loads(Path(path).read_text(encoding="utf-8"))
    benchmark, protocol, rows = _read_stress_arm(saved["source"])
    if (saved["problem"] != protocol["problem"] or saved["regime"] != protocol["regime"]
            or saved["seed"] != protocol["seed"] or saved["first_visit_tests"] != len(saved["predictions"])):
        raise ValueError("saved prediction metadata does not match its response arm")
    if any(left["call"] >= right["call"] for left, right in
           zip(saved["predictions"], saved["predictions"][1:])):
        raise ValueError("first-visit predictions must be in response order")
    initial = rows[:128]
    x = np.asarray([benchmark.domain.normalize(design) for design, _, _ in initial])
    residuals = initial_oof_standardized_residuals(
        x, [design for design, _, _ in initial], np.asarray([g for _, g, _ in initial]))
    records = replay_predictions(saved["predictions"], residuals)
    for record in records:
        design, g, event = rows[record["call"] - 1]
        if (record["call"] <= 128 or tuple(record["design"]) != design
                or record["g"] != g or record["event"] != event):
            raise ValueError("saved first-visit prediction is not paired with its source response")
    # Evaluator-only quantities are attached after all pre-response predictions.
    for record in records:
        design = record["design"]
        risk = benchmark.violation_probability(design)
        record.update(true_violation_probability=risk,
                      true_chance_feasible=risk <= ALPHA,
                      true_quantile_95=benchmark._chance_margin(design))
    return {"problem": protocol["problem"], "seed": protocol["seed"],
            "regime": protocol["regime"], "source": str(path),
            "initial_oof_residuals": len(residuals),
            "new_physical_responses": 0, "summary": _summarize(records),
            "predictions": records}


def analyze_panel(paths):
    arms = [analyze_arm(path) for path in paths]
    if len({(arm["problem"], arm["seed"], arm["regime"]) for arm in arms}) != len(arms):
        raise ValueError("duplicate stress arm")
    groups = {}
    for arm in arms:
        for key in ("all", arm["regime"], arm["regime"] + ":" + arm["problem"]):
            groups.setdefault(key, []).extend(arm["predictions"])
    return {"purpose": "opened-panel development replay; no independent confirmation",
            "new_physical_responses": 0,
            "summary": {key: _summarize(rows) for key, rows in groups.items()},
            "arms": arms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs="*", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    inputs = args.inputs or sorted(Path("outputs").glob("tan_stress_variance_fresh_RZDT[125]_*.json"))
    if not inputs or args.output.exists():
        raise ValueError("input arms are missing or output already exists")
    result = analyze_panel(inputs)
    write_json(args.output, result)
    print(json.dumps({"output": str(args.output), "arms": len(result["arms"]),
                      "first_visits": result["summary"]["all"]["first_visits"],
                      "new_physical_responses": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
