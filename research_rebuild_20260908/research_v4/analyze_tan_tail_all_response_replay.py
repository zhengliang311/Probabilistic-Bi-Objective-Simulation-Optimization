"""Saved-response comparison of first-visit and all-call tail residual updates."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtri

from .analyze_tan_stress_prequential import _read_stress_arm
from .analyze_tan_stress_variance_fresh import _predict_heteroscedastic
from .analyze_tan_tail_shape_quantile import _read_arm
from .constraint_tail_risk import (
    append_prequential_residual, initial_oof_standardized_residuals,
    tail_predict)
from .fixed_search import write_json


ALPHA = .05
INITIAL_CALLS = 128
PROBABILITY_KEYS = {
    "B": "event_probit",
    "G0": "continuous_g_gaussian",
    "G1": "continuous_g_heteroscedastic",
}
FEASIBILITY_KEYS = {
    "B": "event_probit_posterior_feasibility",
    "G0": "continuous_g_posterior_feasibility",
    "G1": "heteroscedastic_posterior_feasibility",
}


def _same_saved_tail(saved, predicted):
    old = saved["predictions"]
    for old_key, key in (("tail_quantile_95", "quantile_95"),
                         ("tail_event_probability", "event_probability")):
        if not np.isclose(old[old_key], predicted[key], rtol=0, atol=1e-12):
            raise ValueError("the saved first-visit tail prediction changed")
    if old["tail_residual_count"] != predicted["residual_count"]:
        raise ValueError("the saved first-visit residual count changed")


def replay_rows(rows, saved_records, initial_residuals, repeat_predictor,
                *, initialization=INITIAL_CALLS):
    """Form only pre-response predictions; callback receives a strict prefix.

    The saved record supplies the same G1 location and scale to both tail
    policies at a first visit. Repeats supply residuals only to the all-call
    policy; no repeat response is evaluated as a new-design prediction.
    """
    if len(rows) <= initialization or len(initial_residuals) != initialization:
        raise ValueError("the initial calibration or response sequence is incomplete")
    by_call = {int(record["call"]): record for record in saved_records}
    if len(by_call) != len(saved_records):
        raise ValueError("duplicate saved first-visit call")
    first_pool = np.asarray(initial_residuals, dtype=float)
    all_pool = first_pool.copy()
    seen = {row[0] for row in rows[:initialization]}
    predictions = []
    first_residuals = []
    repeat_residuals = []
    for index in range(initialization, len(rows)):
        design, g, event = rows[index]
        call = index + 1
        new_design = design not in seen
        saved = by_call.get(call)
        if new_design:
            if (saved is None or tuple(saved["design"]) != design
                    or saved["g"] != g or saved["event"] != event):
                raise ValueError("a saved first-visit record does not match its response")
            old = saved["predictions"]
            mean = float(old["heteroscedastic_mean"])
            scale = float(old["heteroscedastic_noise_scale"])
            original_tail = tail_predict(mean, scale, first_pool)
            _same_saved_tail(saved, original_tail)
            all_tail = tail_predict(mean, scale, all_pool)
            predictions.append({
                "call": call, "design": list(design), "g": g, "event": event,
                "baseline": {
                    key: old[key] for key in
                    (*PROBABILITY_KEYS.values(), *FEASIBILITY_KEYS.values(),
                     "heteroscedastic_mean", "heteroscedastic_noise_scale")},
                "first_visit_tail": {
                    key: float(original_tail[key]) for key in
                    ("quantile_95", "event_probability", "residual_quantile_95",
                     "residual_count")},
                "all_response_tail": {
                    key: float(all_tail[key]) for key in
                    ("quantile_95", "event_probability", "residual_quantile_95",
                     "residual_count")},
            })
        else:
            if saved is not None:
                raise ValueError("a repeat is incorrectly marked as a first visit")
            # Passing rows[:index], rather than the full sequence, makes the
            # repeated-design location/scale fit strictly pre-response.
            mean, scale = repeat_predictor(rows[:index], design)
        innovation = (g - mean) / scale
        all_pool = append_prequential_residual(all_pool, g, mean, scale)
        if new_design:
            first_pool = append_prequential_residual(first_pool, g, mean, scale)
            first_residuals.append(float(innovation))
        else:
            repeat_residuals.append(float(innovation))
        seen.add(design)
    if set(by_call) != {record["call"] for record in predictions}:
        raise ValueError("the saved first-visit set differs from the response schedule")
    return predictions, {
        "initial_residuals": initialization,
        "first_visit_residuals_added": len(first_residuals),
        "repeat_residuals_added": len(repeat_residuals),
        "first_visit_pool_final_count": len(first_pool),
        "all_response_pool_final_count": len(all_pool),
        "first_visit_added_residual_95": float(np.quantile(first_residuals, .95)),
        "repeat_added_residual_95": float(np.quantile(repeat_residuals, .95)),
        "first_visit_pool_final_residual_95": float(np.quantile(first_pool, .95)),
        "all_response_pool_final_residual_95": float(np.quantile(all_pool, .95)),
    }


def _summarize(records, calibrations):
    if not records:
        return None
    actual_g = np.asarray([row["g"] for row in records])
    observed = np.asarray([row["event"] for row in records])
    truth = np.asarray([row["true_chance_feasible"] for row in records])
    true_risk = np.asarray([row["true_violation_probability"] for row in records])
    true_q = np.asarray([row["true_quantile_95"] for row in records])
    models = {}
    for label in ("B", "G0", "G1", "first_visit_tail", "all_response_tail"):
        if label in PROBABILITY_KEYS:
            probability = np.asarray([
                row["baseline"][PROBABILITY_KEYS[label]] for row in records])
            safe = np.asarray([
                row["baseline"][FEASIBILITY_KEYS[label]] >= .5 for row in records])
            quantile = (np.asarray([
                row["baseline"]["heteroscedastic_mean"]
                + ndtri(.95) * row["baseline"]["heteroscedastic_noise_scale"]
                for row in records]) if label == "G1" else None)
        else:
            probability = np.asarray([
                row[label]["event_probability"] for row in records])
            quantile = np.asarray([row[label]["quantile_95"] for row in records])
            safe = quantile <= 0
        p = np.clip(probability, 1e-15, 1 - 1e-15)
        metrics = {
            "false_safe": int(np.sum(safe & ~truth)),
            "severe_false_safe": int(np.sum(safe & (true_risk > .10))),
            "true_safe_covered": int(np.sum(safe & truth)),
            "predicted_safe": int(safe.sum()),
            "event_log_loss": float(np.mean(-observed * np.log(p)
                                           - (1 - observed) * np.log1p(-p))),
        }
        if quantile is not None:
            error = quantile - true_q
            difference = actual_g - quantile
            metrics.update(quantile_95_mae=float(np.mean(np.abs(error))),
                           quantile_95_bias=float(np.mean(error)),
                           pinball_95=float(np.mean(np.maximum(
                               .95 * difference, -.05 * difference))))
        models[label] = metrics
    first_k = np.asarray([
        row["first_visit_tail"]["residual_quantile_95"] for row in records])
    all_k = np.asarray([
        row["all_response_tail"]["residual_quantile_95"] for row in records])
    return {
        "first_visits": len(records), "true_safe": int(truth.sum()),
        "true_unsafe": int((~truth).sum()),
        "calibration": {
            "first_visit_residuals_added": sum(
                item["first_visit_residuals_added"] for item in calibrations),
            "repeat_residuals_added": sum(
                item["repeat_residuals_added"] for item in calibrations),
            "first_visit_mean_residual_95_at_prediction": float(first_k.mean()),
            "all_response_mean_residual_95_at_prediction": float(all_k.mean()),
            "mean_abs_residual_95_difference": float(np.mean(np.abs(all_k - first_k))),
        },
        "models": models,
    }


def _analyze_arm(saved, family):
    source = saved["source"]
    if family == "stress":
        prior_prediction = json.loads(Path(source).read_text(encoding="utf-8"))
        benchmark, protocol, rows = _read_stress_arm(prior_prediction["source"])
        true_quantile = benchmark._chance_margin
        key = "seed"
        first_visit_tests = prior_prediction["first_visit_tests"]
    else:
        standardized = family == "weibull_standardized"
        benchmark, protocol, rows = _read_arm(source, standardized=standardized)
        true_quantile = benchmark.chance_margin
        key = "source_seed"
        first_visit_tests = saved["first_visit_tests"]
    if (saved["problem"] != protocol["problem"]
            or saved["seed"] != protocol[key]
            or saved["regime"] != protocol["regime"]
            or first_visit_tests != len(saved["predictions"])):
        raise ValueError("saved prediction arm does not match its response source")
    initial = rows[:INITIAL_CALLS]
    domain = benchmark.domain
    residuals = initial_oof_standardized_residuals(
        np.asarray([domain.normalize(design) for design, _, _ in initial]),
        [design for design, _, _ in initial],
        np.asarray([g for _, g, _ in initial]))

    def predict_repeat(prefix, design):
        fitted = _predict_heteroscedastic(prefix, len(prefix), design, domain)
        return fitted["heteroscedastic_mean"], fitted["heteroscedastic_noise_scale"]

    predictions, calibration = replay_rows(
        rows, saved["predictions"], residuals, predict_repeat)
    # Analytic truth is evaluator-only, after every pre-response prediction.
    for record in predictions:
        design = record["design"]
        risk = benchmark.violation_probability(design)
        record.update(true_violation_probability=risk,
                      true_chance_feasible=risk <= ALPHA,
                      true_quantile_95=true_quantile(design))
    return {
        "problem": saved["problem"], "seed": saved["seed"],
        "regime": saved["regime"], "source": source,
        "new_physical_responses_in_analysis": 0,
        "source_physical_responses": len(rows),
        "calibration": calibration,
        "summary": _summarize(predictions, [calibration]),
        "predictions": predictions,
    }


def analyze_panel(input_path, *, family):
    saved_panel = json.loads(Path(input_path).read_text(encoding="utf-8"))
    arms = [_analyze_arm(saved, family) for saved in saved_panel["arms"]]
    if len({(arm["problem"], arm["seed"], arm["regime"]) for arm in arms}) != len(arms):
        raise ValueError("the input panel contains duplicate arms")
    groups = {"all": ([], [])}
    for arm in arms:
        keys = ("all", arm["problem"]) if family != "stress" else (
            "all", arm["regime"], arm["regime"] + ":" + arm["problem"])
        for key in keys:
            records, calibrations = groups.setdefault(key, ([], []))
            records.extend(arm["predictions"])
            calibrations.append(arm["calibration"])
    return {
        "purpose": "opened-panel development replay of all-call residual updates",
        "family": family, "source_panel": str(input_path),
        "source_physical_responses": sum(arm["source_physical_responses"] for arm in arms),
        "new_physical_responses_in_analysis": 0,
        "summary": {key: _summarize(*value) for key, value in groups.items()},
        "arms": arms,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", required=True,
                        choices=("weibull_joint", "weibull_standardized", "stress"))
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = analyze_panel(args.input, family=args.family)
    write_json(args.output, result)
    print(json.dumps({"output": str(args.output),
                      "first_visits": result["summary"]["all"]["first_visits"],
                      "repeat_residuals_added": result["summary"]["all"]["calibration"][
                          "repeat_residuals_added"],
                      "new_physical_responses_in_analysis": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
