"""Strict-prefix direct q95 versus frozen ALD/G0/G1 saved-state predictions.

Run predict before score. Prediction reads no scored labels or future response.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .diagnose_tan_bayesian_ald_saved_panel import _prefix_g, _source_decision_prefix
from .direct_g_quantile import fit_direct_g_quantile_95
from .fixed_search import write_json
from .tan_tail_shape_standardized_benchmarks import TanTailShapeStandardizedBenchmark


ROOT = Path(__file__).resolve().parents[1]
ALD = ROOT / "outputs/tan_bayesian_ald_saved_panel_20260928/predictions.json"
PAIRED = ROOT / "outputs/tan_ald_paired_baselines_20260928/scores.json"
OUTPUT = ROOT / "outputs/tan_ald_direct_q_paired_20260928"
METHODS = ("direct", "ALD", "G0", "G1")


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _predict_state(state):
    problem, seed, checkpoint = (state[key] for key in
                                 ("problem", "source_seed", "checkpoint"))
    if checkpoint not in (128, 192) or "numerical_failure" in state:
        raise ValueError("the fixed ALD state is not a scored D128/D192 state")
    source = Path(state["source"])
    protocol = _read(source / "protocol.json")
    if protocol["problem"] != problem or protocol["source_seed"] != seed:
        raise ValueError("saved state and response source disagree")
    domain = TanTailShapeStandardizedBenchmark(problem).domain
    designs = _source_decision_prefix(protocol["source"], domain, checkpoint)
    g = _prefix_g(source / "responses.jsonl", designs, checkpoint)
    targets = [state["next_action"], *state["full_first_axis_front_slice"]]
    target_designs = [tuple(target["design"]) for target in targets]
    if (target_designs[0] != designs[checkpoint]
            or target_designs[1:] != [
                (i, 0, 0, 0, 0) for i in domain.levels[0]]):
        raise ValueError("direct targets differ from fixed ALD targets")
    x = np.asarray([domain.normalize(d) for d in designs[:checkpoint]])
    query = np.asarray([domain.normalize(d) for d in target_designs])
    fitted = fit_direct_g_quantile_95(
        x, designs[:checkpoint], g, penalty=.001)
    if fitted.diagnostics["training_responses"] != checkpoint:
        raise ValueError("direct fit used a response outside the strict prefix")
    q = fitted.predict(query)["quantile_95"]
    if len(q) != len(targets) or not np.isfinite(q).all():
        raise ValueError("invalid direct quantile predictions")
    records = [{"design": list(d), "direct_quantile_95": float(value)}
               for d, value in zip(target_designs, q)]
    return {"problem": problem, "source_seed": seed,
            "checkpoint": checkpoint, "training_responses": checkpoint,
            "next_action": records[0],
            "full_first_axis_front_slice": records[1:]}


def predict():
    path = OUTPUT / "predictions.json"
    if path.exists():
        raise FileExistsError(path)
    frozen = _read(ALD)
    if len(frozen["states"]) != 12:
        raise ValueError("fixed ALD panel does not contain 12 states")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    result = {"purpose": "strict-prefix direct q95 at fixed ALD targets",
              "new_physical_responses": 0, "planned_states": 12,
              "penalty": .001, "states": []}
    for state in frozen["states"]:
        result["states"].append(_predict_state(state))
        write_json(path, result)
    return result


def _match(predicted, paired):
    if len(predicted) != len(paired):
        raise ValueError("direct and paired state counts differ")
    records = []
    for direct_state, paired_state in zip(predicted, paired):
        keys = ("problem", "source_seed", "checkpoint")
        if any(direct_state[key] != paired_state[key] for key in keys):
            raise ValueError("direct and paired state identities differ")
        result = {key: direct_state[key] for key in keys}
        for field in ("next_action", "full_first_axis_front_slice"):
            direct_points = ([direct_state[field]] if field == "next_action"
                             else direct_state[field])
            paired_points = ([paired_state[field]] if field == "next_action"
                             else paired_state[field])
            if len(direct_points) != len(paired_points):
                raise ValueError("direct and paired target counts differ")
            points = []
            for direct_point, paired_point in zip(direct_points, paired_points):
                if direct_point["design"] != paired_point["design"]:
                    raise ValueError("direct and paired target designs differ")
                q = {"direct": direct_point["direct_quantile_95"]}
                q.update({name: paired_point["models"][name]["quantile_95"]
                          for name in METHODS[1:]})
                points.append({"design": direct_point["design"],
                               "quantile_95": q,
                               "true_quantile_95": paired_point["true_quantile_95"],
                               "true_event_probability":
                                   paired_point["true_event_probability"],
                               "true_feasible": paired_point["true_feasible"]})
            result[field] = points[0] if field == "next_action" else points
        records.append(result)
    return records


def _summarize(points):
    true_q = np.asarray([row["true_quantile_95"] for row in points])
    true_p = np.asarray([row["true_event_probability"] for row in points])
    safe = np.asarray([row["true_feasible"] for row in points], dtype=bool)
    result = {"predictions": len(points), "true_feasible": int(safe.sum()),
              "models": {}}
    for name in METHODS:
        q = np.asarray([row["quantile_95"][name] for row in points])
        accepted = q <= 0.
        result["models"][name] = {
            "quantile_95_mae": float(np.mean(np.abs(q - true_q))),
            "q95_at_most_zero": {
                "accepted": int(accepted.sum()),
                "false_acceptance": int(np.sum(accepted & ~safe)),
                "severe_false_acceptance": int(np.sum(accepted & (true_p > .10))),
                "true_feasible_coverage": int(np.sum(accepted & safe)),
                "true_feasible_total": int(safe.sum()),
            },
        }
    return result


def score():
    path = OUTPUT / "scores.json"
    if path.exists():
        raise FileExistsError(path)
    predictions = _read(OUTPUT / "predictions.json")
    if len(predictions["states"]) != predictions["planned_states"]:
        raise ValueError("direct predictions are incomplete")
    matched = _match(predictions["states"], _read(PAIRED)["states"])
    result = {"purpose": "post-prediction paired q95 mechanism diagnostic",
              "new_physical_responses": 0, "states": matched, "aggregates": {}}
    for cohort in ("RZDT1", "RZDT2", "RZDT5", "overall"):
        group = [state for state in matched if cohort == "overall"
                 or state["problem"] == cohort]
        result["aggregates"][cohort] = {}
        for checkpoint in (128, 192, "all"):
            subset = [state for state in group if checkpoint == "all"
                      or state["checkpoint"] == checkpoint]
            next_points = [state["next_action"] for state in subset]
            slice_points = [point for state in subset
                            for point in state["full_first_axis_front_slice"]]
            result["aggregates"][cohort][str(checkpoint)] = {
                "states": len(subset),
                "next_action": _summarize(next_points),
                "full_first_axis_front_slice": _summarize(slice_points),
            }
    write_json(path, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("predict", "score"))
    stage = parser.parse_args().stage
    result = globals()[stage]()
    print(json.dumps({"stage": stage, "states": len(result["states"]),
                      "new_physical_responses": 0}))


if __name__ == "__main__":
    main()
