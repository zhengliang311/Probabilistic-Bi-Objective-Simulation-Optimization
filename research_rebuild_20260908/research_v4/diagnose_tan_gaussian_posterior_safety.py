"""Model-conditional chance-feasibility on the fixed, opened Tan states.

Run ``predict`` before ``score``. Prediction reads strict response prefixes and
existing target designs but no evaluator labels; scoring uses the frozen labels.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtri, ndtr

from .analyze_tan_stress_prequential import _group_events
from .continuous_constraint_risk import fit_constraint_risk
from .diagnose_tan_bayesian_ald_saved_panel import _prefix_g, _source_decision_prefix
from .fixed_search import write_json
from .risk_model import fit_risk
from .tan_tail_shape_standardized_benchmarks import TanTailShapeStandardizedBenchmark


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "outputs/tan_ald_paired_baselines_20260928"
OUTPUT = ROOT / "outputs/tan_gaussian_posterior_safety_20260928"
METHODS = ("ALD", "B", "G0", "G1")


def conditional_safe_probability(mean, latent_variance, threshold):
    """P(M <= threshold) for a fitted Gaussian latent M ~ N(mean, variance)."""
    mu, var, bound = np.broadcast_arrays(mean, latent_variance, threshold)
    result = np.empty(mu.shape, dtype=float)
    positive = var > 0.
    result[positive] = ndtr((bound[positive] - mu[positive]) /
                            np.sqrt(var[positive]))
    result[~positive] = (mu[~positive] <= bound[~positive]).astype(float)
    return result


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _predict_state(saved):
    problem, seed, checkpoint = (saved[k] for k in
                                 ("problem", "source_seed", "checkpoint"))
    source = Path(saved["source"])
    protocol = _read(source / "protocol.json")
    if (protocol["problem"] != problem or protocol["source_seed"] != seed
            or checkpoint not in (128, 192)):
        raise ValueError("baseline state and saved response source disagree")
    domain = TanTailShapeStandardizedBenchmark(problem).domain
    fixed_designs = _source_decision_prefix(protocol["source"], domain, checkpoint)
    g = _prefix_g(source / "responses.jsonl", fixed_designs, checkpoint)
    targets = [saved["next_action"], *saved["full_first_axis_front_slice"]]
    designs = [tuple(row["design"]) for row in targets]
    if (designs[0] != fixed_designs[checkpoint]
            or designs[1:] != [(i, 0, 0, 0, 0) for i in domain.levels[0]]):
        raise ValueError("target designs differ from the fixed baseline panel")
    query = np.asarray([domain.normalize(d) for d in designs])
    rows = [(d, float(y), int(y > 0.)) for d, y in
            zip(fixed_designs[:checkpoint], g)]
    first_x, first_n, first_b = _group_events(rows[:128], domain)
    amplitude = fit_risk(first_x, first_n, first_b, residual=False).diagnostics[
        "selected_feature_amplitude"]
    bx, bn, bb = _group_events(rows, domain)
    binary = fit_risk(bx, bn, bb, residual=False,
                      fixed_feature_amplitude=amplitude)
    bp = binary.predict(query)
    if binary.diagnostics["training_observations"] != checkpoint:
        raise ValueError("B fit exceeded the permitted response prefix")
    posterior = {"B": conditional_safe_probability(
        bp["latent_mean"], bp["latent_variance"], ndtri(.05))}
    components = {"B": {"latent_mean": bp["latent_mean"],
                        "latent_variance": bp["latent_variance"]}}
    if not np.allclose(bp["probability"],
                       [row["models"]["B"]["event_probability"] for row in targets],
                       rtol=1e-7, atol=1e-10):
        raise ValueError("B forecast differs from fixed baseline prediction")

    response_x = np.asarray([domain.normalize(d) for d in
                             fixed_designs[:checkpoint]])
    for name, heteroscedastic in (("G0", False), ("G1", True)):
        fitted = fit_constraint_risk(
            response_x, fixed_designs[:checkpoint], g,
            residual=False, heteroscedastic=heteroscedastic)
        if fitted.diagnostics["training_replicates"] != checkpoint:
            raise ValueError(f"{name} fit exceeded the permitted response prefix")
        gp = fitted.predict(query)
        q95 = gp["mean"] + ndtri(.95) * np.sqrt(gp["noise_variance"])
        if (not np.allclose(gp["probability"],
                            [row["models"][name]["event_probability"]
                             for row in targets], rtol=1e-7, atol=1e-10)
                or not np.allclose(q95,
                                   [row["models"][name]["quantile_95"]
                                    for row in targets], rtol=1e-7, atol=1e-10)):
            raise ValueError(f"{name} forecast differs from fixed baseline prediction")
        posterior[name] = conditional_safe_probability(
            gp["mean"], gp["latent_variance"],
            -ndtri(.95) * np.sqrt(gp["noise_variance"]))
        components[name] = {"latent_mean": gp["mean"],
                            "latent_variance": gp["latent_variance"],
                            "fitted_noise_variance": gp["noise_variance"]}
    records = []
    for i, design in enumerate(designs):
        models = {}
        for name in ("B", "G0", "G1"):
            models[name] = {"posterior_feasibility_probability":
                            float(posterior[name][i]),
                            **{key: float(value[i])
                               for key, value in components[name].items()}}
        models["ALD"] = {
            "posterior_feasibility_probability":
                float(targets[i]["models"]["ALD"]["posterior_feasibility_probability"])}
        records.append({"design": list(design), "models": models})
    return {"problem": problem, "source_seed": seed, "checkpoint": checkpoint,
            "source": str(source), "training_responses": checkpoint,
            "next_action": records[0], "full_first_axis_front_slice": records[1:]}


def predict():
    output = OUTPUT / "predictions.json"
    if output.exists():
        raise FileExistsError(output)
    baseline = _read(BASE / "predictions.json")
    if len(baseline["states"]) != 12:
        raise ValueError("fixed comparison lacks 12 states")
    result = {"purpose": "strict-prefix conditional Gaussian chance feasibility",
              "new_physical_responses": 0, "planned_states": 12, "states": []}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for saved in baseline["states"]:
        state = _predict_state(saved)
        result["states"].append(state)
        write_json(output, result)
        print(json.dumps({k: state[k] for k in
                          ("problem", "source_seed", "checkpoint")}), flush=True)
    return result


def _counts(rows):
    feasible = np.asarray([r["true_feasible"] for r in rows], dtype=bool)
    true_p = np.asarray([r["true_event_probability"] for r in rows])
    result = {"entries": len(rows), "true_feasible": int(feasible.sum()),
              "models": {}}
    for name in METHODS:
        accepted = np.asarray([
            r["models"][name]["posterior_feasibility_probability"] >= .95
            for r in rows], dtype=bool)
        result["models"][name] = {
            "accepted": int(accepted.sum()),
            "false_acceptance": int((accepted & ~feasible).sum()),
            "severe_false_acceptance": int((accepted & (true_p > .10)).sum()),
            "true_feasible_coverage": int((accepted & feasible).sum()),
            "true_feasible_total": int(feasible.sum()),
        }
    return result


def score():
    output = OUTPUT / "scores.json"
    if output.exists():
        raise FileExistsError(output)
    predictions = _read(OUTPUT / "predictions.json")
    if len(predictions["states"]) != 12:
        raise ValueError("prediction stage is incomplete")
    labeled = _read(BASE / "scores.json")
    if len(labeled["states"]) != 12:
        raise ValueError("paired label file lacks 12 states")
    matched = []
    for state, truth in zip(predictions["states"], labeled["states"]):
        if any(state[k] != truth[k] for k in
               ("problem", "source_seed", "checkpoint")):
            raise ValueError("state identity differs from fixed label file")
        record = {k: state[k] for k in
                  ("problem", "source_seed", "checkpoint")}
        for panel in ("next_action", "full_first_axis_front_slice"):
            points = ([state[panel]] if panel == "next_action" else state[panel])
            labels = ([truth[panel]] if panel == "next_action" else truth[panel])
            if len(points) != len(labels):
                raise ValueError("panel lengths differ")
            joined = []
            for point, label in zip(points, labels):
                if point["design"] != label["design"]:
                    raise ValueError("design identity differs from fixed label file")
                joined.append({**point,
                               "true_event_probability":
                                   label["true_event_probability"],
                               "true_feasible": label["true_feasible"]})
            record[panel] = joined[0] if panel == "next_action" else joined
        matched.append(record)
    result = {"purpose": "post-prediction fixed-panel classification scoring",
              "new_physical_responses": 0, "states": matched,
              "posterior_threshold": .95, "aggregates": {}}
    for problem in ("RZDT1", "RZDT2", "RZDT5", "overall"):
        states = [s for s in matched if problem == "overall" or
                  s["problem"] == problem]
        result["aggregates"][problem] = {
            "states": len(states),
            "next_action": _counts([s["next_action"] for s in states]),
            "full_first_axis_front_slice": _counts([
                point for s in states for point in s["full_first_axis_front_slice"]]),
        }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("predict", "score"))
    result = globals()[parser.parse_args().stage]()
    print(json.dumps({"states": len(result["states"]),
                      "new_physical_responses": 0}))


if __name__ == "__main__":
    main()
