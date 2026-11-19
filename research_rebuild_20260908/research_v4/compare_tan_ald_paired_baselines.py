"""Paired pre-response B/G0/G1 comparison at the fixed ALD saved states.

Run ``predict`` before ``score``. Prediction reads only saved G prefixes and
fixed designs. Scoring opens the already saved analytic evaluator labels.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from .analyze_tan_stress_prequential import _group_events
from .continuous_constraint_risk import fit_constraint_risk
from .diagnose_tan_bayesian_ald_saved_panel import (
    _prefix_g, _source_decision_prefix)
from .fixed_search import write_json
from .risk_model import fit_risk
from .tan_tail_shape_standardized_benchmarks import TanTailShapeStandardizedBenchmark


ROOT = Path(__file__).resolve().parents[1]
ALD_OUTPUT = ROOT / "outputs/tan_bayesian_ald_saved_panel_20260928"
OUTPUT = ROOT / "outputs/tan_ald_paired_baselines_20260928"
ALPHA = .05
METHODS = ("ALD", "B", "G0", "G1")


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _predict_state(state):
    if "numerical_failure" in state:
        raise ValueError("the fixed ALD state has no predictions")
    problem, seed, checkpoint = (state[k] for k in
                                 ("problem", "source_seed", "checkpoint"))
    source = Path(state["source"])
    protocol = _read(source / "protocol.json")
    if (protocol["problem"] != problem or protocol["source_seed"] != seed
            or checkpoint not in (128, 192)):
        raise ValueError("state and response source disagree")
    domain = TanTailShapeStandardizedBenchmark(problem).domain
    fixed_designs = _source_decision_prefix(protocol["source"], domain, checkpoint)
    g = _prefix_g(source / "responses.jsonl", fixed_designs, checkpoint)
    targets = [state["next_action"], *state["full_first_axis_front_slice"]]
    designs = [tuple(row["design"]) for row in targets]
    if (designs[0] != fixed_designs[checkpoint]
            or designs[1:] != [(i, 0, 0, 0, 0) for i in domain.levels[0]]):
        raise ValueError("target designs differ from the frozen ALD panel")
    query = np.asarray([domain.normalize(d) for d in designs])
    rows = [(d, float(y), int(y > 0.)) for d, y in
            zip(fixed_designs[:checkpoint], g)]
    initial_x, initial_counts, initial_events = _group_events(rows[:128], domain)
    amplitude = fit_risk(initial_x, initial_counts, initial_events,
                         residual=False).diagnostics["selected_feature_amplitude"]
    x, counts, events = _group_events(rows, domain)
    binary = fit_risk(x, counts, events, residual=False,
                      fixed_feature_amplitude=amplitude)
    if binary.diagnostics["training_observations"] != checkpoint:
        raise ValueError("B fit used a response outside the strict prefix")
    bp = binary.predict(query)
    predictions = {"B": {
        "event_probability": bp["probability"],
        "plug_in_event_probability": ndtr(bp["latent_mean"]),
    }}
    response_x = np.asarray([domain.normalize(d) for d in
                             fixed_designs[:checkpoint]])
    for name, heteroscedastic in (("G0", False), ("G1", True)):
        fitted = fit_constraint_risk(
            response_x, fixed_designs[:checkpoint], g,
            residual=False, heteroscedastic=heteroscedastic)
        if fitted.diagnostics["training_replicates"] != checkpoint:
            raise ValueError(f"{name} fit used a response outside the strict prefix")
        gp = fitted.predict(query)
        predictions[name] = {
            "event_probability": gp["probability"],
            "plug_in_event_probability": gp["plug_in_probability"],
            "quantile_95": gp["mean"] + ndtri(.95) *
                           np.sqrt(gp["noise_variance"]),
        }
    result = []
    for index, target in enumerate(targets):
        models = {name: {key: float(value[index]) for key, value in values.items()}
                  for name, values in predictions.items()}
        models["ALD"] = {
            "event_probability": float(target["mean_event_probability"]),
            "plug_in_event_probability": float(target["mean_event_probability"]),
            "quantile_95": float(target["mean_quantile_95"]),
            "posterior_feasibility_probability":
                float(target["posterior_feasibility_probability"]),
        }
        for values in models.values():
            if (not all(np.isfinite(list(values.values())))
                    or not 0 <= values["event_probability"] <= 1
                    or not 0 <= values["plug_in_event_probability"] <= 1):
                raise ValueError("nonfinite or invalid fixed-panel prediction")
        result.append({"design": list(designs[index]), "models": models})
    return {"problem": problem, "source_seed": seed, "checkpoint": checkpoint,
            "source": str(source), "feature_amplitude_initial_128": amplitude,
            "training_responses": checkpoint,
            "next_action": result[0], "full_first_axis_front_slice": result[1:]}


def predict():
    output = OUTPUT / "predictions.json"
    if output.exists():
        raise FileExistsError(output)
    ald = _read(ALD_OUTPUT / "predictions.json")
    if len(ald["states"]) != 12:
        raise ValueError("ALD fixed panel must contain all 12 states")
    result = {"purpose": "strict-prefix B/G0/G1 predictions at frozen ALD targets",
              "new_physical_responses": 0, "planned_states": 12, "states": []}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for state in ald["states"]:
        predicted = _predict_state(state)
        result["states"].append(predicted)
        write_json(output, result)
        print(json.dumps({"problem": predicted["problem"],
                          "source_seed": predicted["source_seed"],
                          "checkpoint": predicted["checkpoint"]}), flush=True)
    return result


def _match_scored(predictions, scores):
    if len(predictions) != len(scores):
        raise ValueError("prediction and score panel counts differ")
    matched = []
    for pred_state, score_state in zip(predictions, scores):
        identity = ("problem", "source_seed", "checkpoint")
        if any(pred_state[key] != score_state[key] for key in identity):
            raise ValueError("prediction and score state identities differ")
        state = {key: pred_state[key] for key in identity}
        for field in ("next_action", "full_first_axis_front_slice"):
            pred_points = ([pred_state[field]] if field == "next_action"
                           else pred_state[field])
            score_points = ([score_state[field]] if field == "next_action"
                            else score_state[field])
            if len(pred_points) != len(score_points):
                raise ValueError("prediction and score target counts differ")
            points = []
            for predicted, scored in zip(pred_points, score_points):
                if predicted["design"] != scored["design"]:
                    raise ValueError("prediction and score target designs differ")
                points.append({**predicted,
                               "true_event_probability":
                                   scored["true_event_probability"],
                               "true_quantile_95": scored["true_quantile_95"],
                               "true_feasible": scored["true_feasible"]})
            state[field] = points[0] if field == "next_action" else points
        matched.append(state)
    return matched


def _summarize(points):
    truth_p = np.asarray([row["true_event_probability"] for row in points])
    truth_q = np.asarray([row["true_quantile_95"] for row in points])
    truth_safe = np.asarray([row["true_feasible"] for row in points], dtype=bool)
    result = {"predictions": len(points),
              "true_feasible": int(np.sum(truth_safe)), "models": {}}
    for name in METHODS:
        p = np.asarray([row["models"][name]["event_probability"]
                        for row in points])
        physical_p = np.asarray([
            row["models"][name]["plug_in_event_probability"]
            for row in points])
        accepted = physical_p <= ALPHA
        model = {
            "event_probability_mae": float(np.mean(np.abs(p - truth_p))),
            "expected_brier": float(np.mean(
                truth_p * (1. - p) ** 2 + (1. - truth_p) * p ** 2)),
            "physical_plug_in_p_at_most_0.05": {
                "accepted": int(np.sum(accepted)),
                "false_acceptance": int(np.sum(accepted & ~truth_safe)),
                "severe_false_acceptance": int(np.sum(accepted & (truth_p > .10))),
                "true_feasible_coverage": int(np.sum(accepted & truth_safe)),
                "true_feasible_total": int(np.sum(truth_safe)),
            },
        }
        if name != "B":
            q = np.asarray([row["models"][name]["quantile_95"]
                            for row in points])
            model["quantile_95_mae"] = float(np.mean(np.abs(q - truth_q)))
        if name == "ALD":
            posterior_safe = np.asarray([
                row["models"][name]["posterior_feasibility_probability"] >= .95
                for row in points])
            model["posterior_feasibility_at_least_0.95"] = {
                "accepted": int(np.sum(posterior_safe)),
                "false_acceptance": int(np.sum(posterior_safe & ~truth_safe)),
                "severe_false_acceptance":
                    int(np.sum(posterior_safe & (truth_p > .10))),
                "true_feasible_coverage": int(np.sum(posterior_safe & truth_safe)),
                "true_feasible_total": int(np.sum(truth_safe)),
            }
        result["models"][name] = model
    return result


def score():
    output = OUTPUT / "scores.json"
    if output.exists():
        raise FileExistsError(output)
    predictions = _read(OUTPUT / "predictions.json")
    if len(predictions["states"]) != predictions["planned_states"]:
        raise ValueError("baseline predictions are incomplete")
    saved_scores = _read(ALD_OUTPUT / "scores.json")
    matched = _match_scored(predictions["states"], saved_scores["states"])
    result = {"purpose": "post-prediction paired analytic evaluator scoring",
              "new_physical_responses": 0, "states": matched, "aggregates": {}}
    for problem in ("RZDT1", "RZDT2", "RZDT5", "overall"):
        states = [state for state in matched
                  if problem == "overall" or state["problem"] == problem]
        next_points = [state["next_action"] for state in states]
        front_points = [point for state in states
                        for point in state["full_first_axis_front_slice"]]
        result["aggregates"][problem] = {
            "states": len(states), "next_action": _summarize(next_points),
            "full_first_axis_front_slice": _summarize(front_points)}
    write_json(output, result)
    return result


def forecast_threshold():
    """Supplement: apply one numerical p <= .05 rule to all event forecasts."""
    output = OUTPUT / "forecast_threshold_scores.json"
    if output.exists():
        raise FileExistsError(output)
    scored = _read(OUTPUT / "scores.json")
    result = {
        "purpose": "descriptive shared threshold on each method's event forecast",
        "relationship_to_primary":
            "Supplementary comparison; original physical plug-in rule remains primary",
        "new_physical_responses": 0, "aggregates": {},
    }
    for problem in ("RZDT1", "RZDT2", "RZDT5", "overall"):
        states = [state for state in scored["states"]
                  if problem == "overall" or state["problem"] == problem]
        result["aggregates"][problem] = {}
        for panel in ("next_action", "full_first_axis_front_slice"):
            points = ([state[panel] for state in states] if panel == "next_action"
                      else [point for state in states for point in state[panel]])
            truth_p = np.asarray([row["true_event_probability"] for row in points])
            truth_safe = np.asarray([row["true_feasible"] for row in points],
                                    dtype=bool)
            models = {}
            for name in METHODS:
                forecast = np.asarray([
                    row["models"][name]["event_probability"] for row in points])
                accepted = forecast <= ALPHA
                models[name] = {
                    "accepted": int(np.sum(accepted)),
                    "false_acceptance": int(np.sum(accepted & ~truth_safe)),
                    "severe_false_acceptance":
                        int(np.sum(accepted & (truth_p > .10))),
                    "true_feasible_coverage": int(np.sum(accepted & truth_safe)),
                    "true_feasible_total": int(np.sum(truth_safe)),
                }
            result["aggregates"][problem][panel] = {
                "predictions": len(points), "models": models}
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("predict", "score", "forecast_threshold"))
    stage = parser.parse_args().stage
    result = globals()[stage]()
    print(json.dumps({"stage": stage,
                      "states": len(result["states"]) if "states" in result else 12,
                      "new_physical_responses": 0}))


if __name__ == "__main__":
    main()
