"""Pre-response event-risk comparison on one saved Tan learning arm.

Only the first learning response at a previously unseen design is scored.
Neither model receives that response, future responses, or Tan analytic truth
before its prediction is fixed. The script never calls a simulator.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .analyze_tan_prospective_panel import _resolve
from .analyze_tan_risk_aware_action import RULES, SEEDS, _check_arm
from .continuous_constraint_risk import fit_constraint_risk
from .diagnose_risk_generalization import CALIBRATION_EDGES
from .fixed_search import write_json
from .risk_model import fit_risk
from .sequential_kg_search import _posterior_risk_feasibility
from .tan_benchmarks import TanBenchmark


def _read_events(source, domain):
    """Reconcile every physical decision and its immediately following response."""
    rows, tests = [], []
    seen = set()
    pending_decision = pending_candidate = pending_action = None
    last_model = None
    violations = 0
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            event = json.loads(line)
            kind = event["event"]
            if kind == "model":
                risk = event["risk"]
                if (pending_decision is not None or event["calls"] != len(rows)
                        or risk["training_observations"] != len(rows)
                        or risk["training_violations"] != violations):
                    raise ValueError(f"{source}: model uses responses outside its recorded prefix")
                last_model = event
            elif kind == "candidate":
                if (pending_candidate is not None or pending_decision is not None
                        or event["calls"] != len(rows) or len(rows) < 128):
                    raise ValueError(f"{source}: candidate chronology disagrees with responses")
                pending_candidate = event
            elif kind == "action_scores":
                if (pending_candidate is None or pending_action is not None
                        or event["calls"] != len(rows)):
                    raise ValueError(f"{source}: action lacks a same-prefix candidate event")
                pending_action = event
            elif kind == "decision":
                if (pending_decision is not None or event["calls_before"] != len(rows)
                        or event["replications"] != 1):
                    raise ValueError(f"{source}: physical decision chronology is inconsistent")
                design = domain.validate_design(event["design"])
                phase = "initialization" if len(rows) < 128 else "learning"
                if event["phase"] != phase:
                    raise ValueError(f"{source}: decision phase is inconsistent")
                if phase == "learning":
                    if (last_model is None or last_model["calls"] != len(rows)
                            or pending_candidate is None or pending_action is None
                            or pending_action["selected_design"] != list(design)
                            or pending_action["selected_type"] !=
                            ("repeat" if design in seen else "new")):
                        raise ValueError(f"{source}: learning action lacks a matched pre-response model")
                elif pending_candidate is not None or pending_action is not None:
                    raise ValueError(f"{source}: initialization has a learning action")
                pending_decision = (design, phase, last_model)
            elif kind == "responses":
                if pending_decision is None:
                    raise ValueError(f"{source}: response lacks its physical decision")
                design, phase, pre_model = pending_decision
                if (event["design"] != list(design) or event["phase"] != phase
                        or len(event["values"]) != 1 or len(event["values"][0]) != 3
                        or event["attempted"] != len(rows) + 1
                        or event["completed"] != len(rows) + 1):
                    raise ValueError(f"{source}: response does not match its pending decision")
                g = float(event["values"][0][2])
                if not np.isfinite(g):
                    raise ValueError(f"{source}: nonfinite saved constraint response")
                if phase == "learning" and design not in seen:
                    tests.append({"index": len(rows), "call": len(rows) + 1,
                                  "design": list(design),
                                  "selected_feature_amplitude":
                                      pre_model["risk"]["selected_feature_amplitude"]})
                rows.append((design, g, int(g > 0)))
                seen.add(design)
                violations += int(g > 0)
                pending_decision = pending_candidate = pending_action = None
            elif kind == "resumed":
                if pending_decision is not None:
                    raise ValueError(f"{source}: resume amid an unfinished physical response")
            else:
                raise ValueError(f"{source}: unexpected event {kind}")
    if (len(rows) != 257 or not tests or pending_decision is not None
            or pending_candidate is not None or pending_action is not None):
        raise ValueError(f"{source}: incomplete saved learning chronology")
    return rows, tests


def _predict_prefix(rows, index, design, amplitude, domain):
    """Fit both working models using exactly rows[:index]."""
    prefix = rows[:index]
    grouped = {}
    for point, _, violation in prefix:
        if point not in grouped:
            grouped[point] = [0, 0]
        grouped[point][0] += 1
        grouped[point][1] += violation
    points = list(grouped)
    x = np.asarray([domain.normalize(point) for point in points], dtype=float)
    counts = np.asarray([grouped[point][0] for point in points], dtype=int)
    events = np.asarray([grouped[point][1] for point in points], dtype=int)
    binary = fit_risk(x, counts, events, residual=False,
                      fixed_feature_amplitude=amplitude)
    if (binary.diagnostics["training_observations"] != index
            or binary.diagnostics["selected_feature_amplitude"] != amplitude):
        raise ValueError("event-model fit does not match the pre-response prefix")
    response_designs = [point for point, _, _ in prefix]
    continuous = fit_constraint_risk(
        np.asarray([domain.normalize(point) for point in response_designs]),
        response_designs, np.asarray([g for _, g, _ in prefix]),
        residual=False, heteroscedastic=False)
    query = np.asarray([domain.normalize(design)])
    binary_prediction = binary.predict(query)
    p_binary = float(binary_prediction["probability"][0])
    q_binary = float(_posterior_risk_feasibility(binary_prediction, .05)[0])
    p_continuous = float(continuous.predict(query)["probability"][0])
    if not (0 <= p_binary <= 1 and 0 <= q_binary <= 1
            and 0 <= p_continuous <= 1):
        raise ValueError("nonprobability risk prediction")
    return {"event_probit": p_binary, "continuous_g_gaussian": p_continuous,
            "event_probit_posterior_feasibility": q_binary}


def _scores(records, model, *, boundary=False):
    selected = [row for row in records if not boundary or row["chance_boundary"]]
    if not selected:
        return None
    prediction = np.asarray([row["predictions"][model] for row in selected])
    observed = np.asarray([row["event"] for row in selected])
    truth = np.asarray([row["true_violation_probability"] for row in selected])
    clipped = np.clip(prediction, 1e-15, 1 - 1e-15)
    loss = -(observed * np.log(clipped) + (1 - observed) * np.log1p(-clipped))
    expected_loss = -(truth * np.log(clipped) + (1 - truth) * np.log1p(-clipped))
    bins = []
    for low, high in zip(CALIBRATION_EDGES[:-1], CALIBRATION_EDGES[1:]):
        inside = (prediction >= low) & (prediction < high if high < 1 else prediction <= high)
        if np.any(inside):
            bins.append({"range": [low, high], "responses": int(inside.sum()),
                         "observed_violations": int(observed[inside].sum()),
                         "predicted_violations": float(prediction[inside].sum())})
    return {"responses": len(selected),
            "observed_violations": int(observed.sum()),
            "predicted_violations": float(prediction.sum()),
            "true_expected_violations": float(truth.sum()),
            "log_loss": float(loss.mean()),
            "brier": float(np.mean((prediction - observed) ** 2)),
            "expected_log_loss": float(expected_loss.mean()),
            "expected_brier": float(np.mean(truth * (1 - prediction) ** 2
                                             + (1 - truth) * prediction ** 2)),
            "calibration": bins}


def _posterior_feasibility_scores(records, *, boundary=False):
    selected = [row for row in records if not boundary or row["chance_boundary"]]
    if not selected:
        return None
    predicted_safe = np.asarray([
        row["predictions"]["event_probit_posterior_feasibility"] >= .5
        for row in selected])
    true_safe = np.asarray([row["true_chance_feasible"] for row in selected])
    return {"responses": len(selected), "predicted_safe": int(predicted_safe.sum()),
            "true_safe": int(true_safe.sum()),
            "false_safe": int((predicted_safe & ~true_safe).sum()),
            "false_excluded": int((~predicted_safe & true_safe).sum())}


def analyze_arm(source, problem, seed, rule):
    source = Path(source)
    _, _, benchmark = _check_arm(source, problem, seed, rule)
    rows, tests = _read_events(source, benchmark.domain)
    # Finish all saved-response predictions before consulting analytic Tan truth.
    for test in tests:
        test["predictions"] = _predict_prefix(
            rows, test["index"], tuple(test["design"]),
            test["selected_feature_amplitude"], benchmark.domain)
        test["g"] = rows[test["index"]][1]
        test["event"] = rows[test["index"]][2]
    for test in tests:
        p_true = benchmark.violation_probability(test["design"])
        test["true_violation_probability"] = p_true
        test["true_chance_feasible"] = p_true <= .05
        test["chance_boundary"] = .025 <= p_true <= .10
        del test["index"]
    labels = ("event_probit", "continuous_g_gaussian")
    return {"problem": problem, "seed": seed, "rule": rule,
            "source": str(source), "physical_responses_reused": 257,
            "new_physical_responses": 0, "first_visit_tests": len(tests),
            "models": {label: {"all": _scores(tests, label),
                               "chance_boundary": _scores(tests, label, boundary=True)}
                       for label in labels},
            "event_probit_posterior_feasibility": {
                "all": _posterior_feasibility_scores(tests),
                "chance_boundary": _posterior_feasibility_scores(tests, boundary=True)},
            "predictions": tests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path,
                        default=Path("reviews/tan_risk_aware_action_manifest_20260927.json"))
    parser.add_argument("--problem", choices=("RZDT1", "RZDT2", "RZDT5"), required=True)
    parser.add_argument("--seed", type=int, choices=SEEDS, required=True)
    parser.add_argument("--rule", choices=tuple(RULES), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    entries = json.loads(args.manifest.read_text(encoding="utf-8"))["pairs"]
    matches = [row for row in entries if row["problem"] == args.problem
               and row["seed"] == args.seed]
    if len(matches) != 1:
        raise ValueError("manifest does not identify exactly one requested arm")
    result = analyze_arm(_resolve(matches[0][args.rule]), args.problem, args.seed, args.rule)
    write_json(args.output, result)
    print(json.dumps({"output": str(args.output), "first_visit_tests": result["first_visit_tests"],
                      "models": result["models"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
