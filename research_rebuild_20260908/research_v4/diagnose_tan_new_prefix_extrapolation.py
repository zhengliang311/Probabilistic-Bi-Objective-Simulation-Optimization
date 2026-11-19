"""Saved-prefix model predictions, followed by separate Tan-truth diagnosis.

The prediction command uses only response prefixes, fixed first-axis designs,
and pre-response P1_B candidate pools. It makes no simulator calls. The truth
command reads only the saved predictions and then evaluator-only Tan functions.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from .adaptive_b_g0_step import _StandardizedG0Risk, _history
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import _arrays, _json
from .objective_models import fit_objective
from .risk_model import fit_risk
from .tan_benchmarks import TanBenchmark


ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "outputs/tan_p1_area_six_state_20261003"
PREDICTIONS = ROOT / "outputs/tan_new_prefix_extrapolation_predictions_20261003.json"
DIAGNOSIS = ROOT / "outputs/tan_new_prefix_extrapolation_diagnosis_20261003.json"
ARMS = tuple((problem, seed) for problem in ("RZDT1", "RZDT2", "RZDT5")
             for seed in (2026092713, 2026092714))
ALPHA = 0.05
Z_ALPHA = float(ndtri(ALPHA))
Z95 = float(ndtri(0.95))


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _posterior_safe(mean, variance):
    sd = np.sqrt(np.maximum(np.asarray(variance, dtype=float), 0.))
    return np.where(sd > 0., ndtr((Z_ALPHA-mean)/np.maximum(sd, 1e-300)),
                    (np.asarray(mean) <= Z_ALPHA).astype(float))


def predict_arm(problem, seed):
    arm = STUDY / f"{problem}_{seed}"
    protocol = _read(arm / "shared/protocol.json")
    reference = _read(Path(protocol["source"]) / "protocol.json")["reference"]
    rows = [json.loads(line) for line in
            (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    decision = _read(arm / "P1_B/decision_129.json")
    if (len(rows) != 128 or protocol["response_stream"] != 20261003
            or decision["calls_before"] != 128 or decision["policy"] != "P1_B"
            or decision["candidate_diagnostics"]["candidate_rule"] != "P1"):
        raise ValueError(f"{problem}/{seed}: expected saved pre-response P1_B state")
    domain = TanBenchmark(problem).domain
    stats, observations = _history(rows, domain)
    designs, x_train, counts, means, sse, violations = _arrays(stats, domain)
    objectives = tuple(fit_objective(x_train, counts, means[:, j], sse[:, j],
                                     residual=True, ard=False) for j in range(2))
    binary = fit_risk(x_train, counts, violations, residual=False)
    response_designs = [row.design for row in observations]
    response_x = np.asarray([domain.normalize(point) for point in response_designs])
    response_g = np.asarray([row.constraint for row in observations])
    continuous = fit_constraint_risk(response_x, response_designs, response_g,
                                     residual=False, heteroscedastic=False)
    if not all(model.diagnostics["converged"]
               for model in (*objectives, binary, continuous)):
        raise RuntimeError(f"{problem}/{seed}: prefix fit failed")
    axis = tuple((value,) + (0,)*(domain.dimension-1)
                 for value in domain.levels[0])
    pool = tuple(domain.validate_design(point) for point in decision["candidate_pool"])
    panel = tuple(dict.fromkeys((*axis, *pool)))
    index = {point: k for k, point in enumerate(panel)}
    x = np.asarray([domain.normalize(point) for point in panel])
    objective_means = np.column_stack([model.predict(x)["mean"] for model in objectives])
    risks = {"B": binary, "G0": _StandardizedG0Risk(continuous)}
    risk_predictions = {}
    for name, model in risks.items():
        prediction = model.predict(x)
        risk_predictions[name] = {
            "next_event_violation_probability": prediction["probability"].tolist(),
            "posterior_chance_feasibility_probability":
                _posterior_safe(prediction["latent_mean"],
                                prediction["latent_variance"]).tolist(),
        }
    physical = continuous.predict(x)
    risk_predictions["G0"]["conditional_q95"] = (
        physical["mean"] + Z95*np.sqrt(physical["noise_variance"])).tolist()
    seen = set(response_designs)
    return {
        "problem": problem, "seed": seed, "response_stream": 20261003,
        "training_responses": 128, "new_physical_calls": 0,
        "reference": reference, "axis_size": len(axis), "pool_size": len(pool),
        "panel": [list(point) for point in panel],
        "slices": {"public_first_axis": list(range(len(axis))),
                   "saved_P1_B_pool": [index[point] for point in pool]},
        "training_unique_designs": len(designs),
        "training_designs_on_axis": sum(point in seen for point in axis),
        "pool_axis_overlap": sum(point in set(axis) for point in pool),
        "objective_mean": objective_means.tolist(), "risk": risk_predictions,
    }


def predict_all():
    result = {f"{problem}_{seed}": predict_arm(problem, seed) for problem, seed in ARMS}
    with PREDICTIONS.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, default=_json)
        stream.write("\n")
    return {key: {"axis": row["axis_size"], "pool": row["pool_size"],
                  "panel": len(row["panel"])} for key, row in result.items()}


def _classification(predicted, safe, severe):
    accepted = np.asarray(predicted, dtype=bool)
    return {"accepted": int(accepted.sum()),
            "true_safe_covered": int(np.count_nonzero(accepted & safe)),
            "false_accepted": int(np.count_nonzero(accepted & ~safe)),
            "severe_false_accepted": int(np.count_nonzero(accepted & severe))}


def evaluate_arm(saved):
    # Evaluator truth is deliberately unavailable to predict_arm/predict_all.
    from .tan_stress_benchmarks import TanStressBenchmark

    benchmark = TanStressBenchmark(saved["problem"], "heteroscedastic_gaussian")
    panel = [tuple(point) for point in saved["panel"]]
    y = np.asarray([benchmark.mean_response(point)[:2] for point in panel])
    p = np.asarray([benchmark.violation_probability(point) for point in panel])
    q95 = np.asarray([benchmark.mean_response(point)[2]
                      + Z95*benchmark.noise_scale(point) for point in panel])
    yhat = np.asarray(saved["objective_mean"])
    reference = np.asarray(saved["reference"])
    safe, severe = p <= ALPHA, p > 0.10
    inside = np.all(y < reference, axis=1)
    predicted_inside = np.all(yhat < reference, axis=1)
    result = {}
    for name, ix_list in saved["slices"].items():
        ix = np.asarray(ix_list, dtype=int)
        relevant = safe[ix] & inside[ix]
        objective = {
            "true_inside_reference": int(inside[ix].sum()),
            "true_safe_inside_reference": int(relevant.sum()),
            "predicted_mean_inside_reference": int(predicted_inside[ix].sum()),
            "missed_true_inside_reference": int(np.count_nonzero(
                inside[ix] & ~predicted_inside[ix])),
            "missed_true_safe_inside_reference": int(np.count_nonzero(
                relevant & ~predicted_inside[ix])),
            "false_predicted_inside_reference": int(np.count_nonzero(
                predicted_inside[ix] & ~inside[ix])),
            "f2_mae": float(np.abs(yhat[ix, 1]-y[ix, 1]).mean()),
            "f2_bias": float((yhat[ix, 1]-y[ix, 1]).mean()),
            "f2_mae_true_safe_inside_reference":
                float(np.abs(yhat[ix[relevant], 1]-y[ix[relevant], 1]).mean())
                if relevant.any() else None,
        }
        risk = {}
        for model_name, values in saved["risk"].items():
            phat = np.asarray(values["next_event_violation_probability"])[ix]
            Q = np.asarray(values["posterior_chance_feasibility_probability"])[ix]
            cell = {
                "true_safe_count": int(safe[ix].sum()),
                "next_event_rule": _classification(phat <= ALPHA, safe[ix], severe[ix]),
                "posterior_95_percent_rule": _classification(Q >= .95, safe[ix], severe[ix]),
                "violation_probability_mae": float(np.abs(phat-p[ix]).mean()),
            }
            if "conditional_q95" in values:
                predicted_q95 = np.asarray(values["conditional_q95"])[ix]
                cell["conditional_q95_mae"] = float(np.abs(predicted_q95-q95[ix]).mean())
                cell["conditional_q95_bias"] = float((predicted_q95-q95[ix]).mean())
            risk[model_name] = cell
        result[name] = {"size": len(ix), "objective": objective, "risk": risk}
    origin = (0,)*(benchmark.domain.dimension)
    if origin in panel:
        k = panel.index(origin)
        result["origin"] = {"design": list(origin),
                            "true_objective_mean": y[k].tolist(),
                            "predicted_objective_mean": yhat[k].tolist(),
                            "true_violation_probability": float(p[k]),
                            "true_conditional_q95": float(q95[k]),
                            "B": {name: float(saved["risk"]["B"][name][k]) for name in
                                  ("next_event_violation_probability",
                                   "posterior_chance_feasibility_probability")},
                            "G0": {name: float(saved["risk"]["G0"][name][k]) for name in
                                   ("next_event_violation_probability",
                                    "posterior_chance_feasibility_probability",
                                    "conditional_q95")}}
    return result


def evaluate_all():
    saved = _read(PREDICTIONS)
    result = {key: {"problem": row["problem"], "seed": row["seed"],
                    "axis_size": row["axis_size"], "pool_size": row["pool_size"],
                    "training_designs_on_axis": row["training_designs_on_axis"],
                    "pool_axis_overlap": row["pool_axis_overlap"],
                    "slices": evaluate_arm(row)} for key, row in saved.items()}
    with DIAGNOSIS.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, default=_json)
        stream.write("\n")
    return {key: {slice_name: {"objective_missed_safe":
                        cell["objective"]["missed_true_safe_inside_reference"],
                        "B_Q_covered": cell["risk"]["B"]["posterior_95_percent_rule"]["true_safe_covered"],
                        "G0_Q_covered": cell["risk"]["G0"]["posterior_95_percent_rule"]["true_safe_covered"]}
                  for slice_name, cell in row["slices"].items() if slice_name != "origin"}
            for key, row in result.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("predict", "evaluate"))
    args = parser.parse_args()
    print(json.dumps(predict_all() if args.phase == "predict" else evaluate_all(),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
