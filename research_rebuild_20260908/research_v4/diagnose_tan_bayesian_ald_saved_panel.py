"""Fixed ALD mass-HMC predictions and post-prediction scoring on saved Tan arms.

Run ``predict`` before ``score``. The former reads only prefix G responses;
the latter opens evaluator truth and the next saved G after predictions exist.
"""

import argparse
import json
from itertools import islice
from pathlib import Path

import numpy as np

from .bayesian_ald_constraint import (
    BayesianALDConstraint, _BETA_MEAN, _BETA_SD, _ETA_MEAN, _ETA_SD,
    _scale_features, initial_g_normalization)
from .diagnose_tan_bayesian_ald_hmc import logposterior_and_gradient
from .diagnose_tan_bayesian_ald_mass_hmc import (
    CHAINS, FIRST_WARMUP, SECOND_WARMUP, sample_mass_hmc)
from .diagnose_tan_bayesian_ald_sampler import (
    _rough_autocorrelation_diagnostics, _split_rhat)
from .features import tan_features
from .fixed_search import write_json
from .run_tan_stress_fixed_sequences import PROBLEM_CODE
from .run_tan_tail_shape_fixed_sequences import MANIFEST, arms
from .run_tan_tail_shape_standardized_fixed_sequences import (
    REGIME, arm_dir)
from .tan_tail_shape_standardized_benchmarks import TanTailShapeStandardizedBenchmark


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs/tan_bayesian_ald_saved_panel_20260928"
CHECKPOINTS = (128, 192)


def _prefix_g(path, designs, checkpoint):
    """Read precisely the permitted G prefix, without parsing future rows."""
    result = []
    with Path(path).open(encoding="utf-8") as stream:
        for index, line in enumerate(islice(stream, checkpoint)):
            row = json.loads(line)
            if row["call"] != index + 1 or tuple(row["design"]) != designs[index]:
                raise ValueError("prefix response and fixed design sequence disagree")
            result.append(float(row["response"][2]))
    if len(result) != checkpoint:
        raise ValueError("saved arm lacks the permitted response prefix")
    return np.asarray(result)


def _source_decision_prefix(source, domain, checkpoint):
    """Read decision events through D+1, never decode source response events."""
    designs = []
    with (Path(source) / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            if '"event": "decision"' not in line:
                continue
            event = json.loads(line)
            if event["calls_before"] != len(designs):
                raise ValueError("source decision order disagrees with checkpoint")
            designs.append(domain.validate_design(event["design"]))
            if len(designs) == checkpoint + 1:
                break
    if len(designs) != checkpoint + 1:
        raise ValueError("source lacks the next fixed design decision")
    return tuple(designs)


def _next_event(path, checkpoint, expected_design):
    """Open the next saved G only in the post-prediction scoring phase."""
    with Path(path).open(encoding="utf-8") as stream:
        line = next(islice(stream, checkpoint, checkpoint + 1))
    row = json.loads(line)
    if row["call"] != checkpoint + 1 or tuple(row["design"]) != expected_design:
        raise ValueError("next response and predicted action design disagree")
    return int(float(row["response"][2]) > 0.)


def _diagnostics(chains):
    """Prediction-functional diagnostics from four independent chains."""
    rhat = np.asarray(_split_rhat(chains), dtype=float)
    ess = np.asarray([[
        _rough_autocorrelation_diagnostics(trace)["rough_effective_draws"]
        for trace in chain.T] for chain in chains], dtype=object)
    finite_ess = [float(value) for value in ess.flat if value is not None]
    return {
        "split_rhat": rhat.tolist(),
        "next_split_rhat": float(rhat[0]),
        "front_max_split_rhat": float(np.max(rhat[1:])),
        "next_min_rough_ess": min(float(v) for v in ess[:, 0] if v is not None),
        "front_min_rough_ess": min(
            float(v) for v in ess[:, 1:].flat if v is not None),
        "min_rough_ess_all_points": min(finite_ess),
    }


def _predict_state(problem, seed, checkpoint):
    source = arm_dir(problem, seed)
    protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    if (protocol["problem"] != problem or protocol["source_seed"] != seed
            or protocol["regime"] != REGIME or protocol["source_rule"] != "feasible"):
        raise ValueError("saved response protocol differs from fixed study cohort")
    benchmark = TanTailShapeStandardizedBenchmark(problem)
    domain = benchmark.domain  # Public design levels; no evaluator truth is read.
    designs = _source_decision_prefix(protocol["source"], domain, checkpoint)
    g = _prefix_g(source / "responses.jsonl", designs, checkpoint)
    center, scale = initial_g_normalization(g[:128])
    x = np.asarray([domain.normalize(design) for design in designs[:checkpoint]])
    next_design = designs[checkpoint]
    front = tuple((first, 0, 0, 0, 0) for first in domain.levels[0])
    prediction_designs = (next_design,) + front
    prediction_x = np.asarray([domain.normalize(d) for d in prediction_designs])
    phi, psi = tan_features(x), _scale_features(x)
    target = lambda z: logposterior_and_gradient(z, phi, psi, g, center, scale)
    q_chains, p_chains, chain_diagnostics = [], [], []
    for chain in range(1, CHAINS + 1):
        rng = np.random.default_rng(np.random.SeedSequence(
            [20260928, 5, PROBLEM_CODE[problem], seed, checkpoint, chain]))
        start = np.zeros(17) if chain == 1 else rng.normal(size=17)
        draws, diagnostics = sample_mass_hmc(target, rng, start=start)
        model = BayesianALDConstraint(
            _BETA_MEAN + draws[:, :11] * _BETA_SD,
            _ETA_MEAN + draws[:, 11:] * _ETA_SD,
            np.full(len(draws), 1. / len(draws)), center, scale, len(g))
        paths = model.joint_paths(prediction_x)
        q_chains.append(paths["quantile_95"])
        p_chains.append(paths["event_probability"])
        chain_diagnostics.append({"chain": chain, **diagnostics})
    q_chains, p_chains = np.asarray(q_chains), np.asarray(p_chains)
    q = np.mean(q_chains, axis=(0, 1))
    p = np.mean(p_chains, axis=(0, 1))
    feasibility = np.mean(q_chains <= 0., axis=(0, 1))
    records = [{
        "design": list(design),
        "mean_quantile_95": float(q[index]),
        "mean_event_probability": float(p[index]),
        "posterior_feasibility_probability": float(feasibility[index]),
    } for index, design in enumerate(prediction_designs)]
    return {
        "problem": problem, "source_seed": seed, "checkpoint": checkpoint,
        "next_call": checkpoint + 1, "source": str(source),
        "response_normalization": {"center": center, "scale": scale},
        "next_action": records[0], "full_first_axis_front_slice": records[1:],
        "q95_diagnostics": _diagnostics(q_chains),
        "event_probability_diagnostics": _diagnostics(p_chains),
        "chains": chain_diagnostics,
    }


def predict():
    path = OUTPUT / "predictions.json"
    if path.exists():
        raise FileExistsError(path)
    planned = [(problem, seed, checkpoint) for problem, seed in arms(MANIFEST)
               for checkpoint in CHECKPOINTS]
    result = {
        "purpose": "opened development panel; pre-response conditional risk diagnosis",
        "new_physical_responses": 0,
        "planned_states": len(planned),
        "sampler": {"chains": CHAINS, "first_warmup": FIRST_WARMUP,
                    "second_warmup": SECOND_WARMUP, "particles_per_chain": 512,
                    "thin": 2, "leapfrog_steps": 24,
                    "inverse_mass": ".8 warmup covariance + .2 diagonal + .01 I"},
        "states": [],
    }
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for problem, seed, checkpoint in planned:
        try:
            state = _predict_state(problem, seed, checkpoint)
        except (FloatingPointError, np.linalg.LinAlgError) as error:
            state = {"problem": problem, "source_seed": seed,
                     "checkpoint": checkpoint,
                     "numerical_failure": f"{type(error).__name__}: {error}"}
        result["states"].append(state)
        write_json(path, result)
        print(json.dumps({"problem": problem, "seed": seed,
                          "checkpoint": checkpoint,
                          "numerical_failure": state.get("numerical_failure")},
                         ensure_ascii=False), flush=True)
    return result


def _score_points(predicted, benchmark):
    """Evaluator-only truth enters here, after the predictions file exists."""
    result = []
    for point in predicted:
        design = tuple(point["design"])
        true_q = float(benchmark.chance_margin(design))
        true_p = float(benchmark.violation_probability(design))
        p = point["mean_event_probability"]
        result.append({
            **point, "true_quantile_95": true_q,
            "true_event_probability": true_p,
            "true_feasible": bool(true_p <= .05),
            "true_probability_expected_brier":
                true_p * (1. - p) ** 2 + (1. - true_p) * p ** 2,
        })
    return result


def _aggregate(points, *, realized_events=None):
    q_error = [abs(r["mean_quantile_95"] - r["true_quantile_95"])
               for r in points]
    p_error = [abs(r["mean_event_probability"] - r["true_event_probability"])
               for r in points]
    safe_true = sum(r["true_feasible"] for r in points)
    result = {
        "points": len(points), "true_feasible_points": safe_true,
        "quantile_95_mae": float(np.mean(q_error)),
        "event_probability_mae": float(np.mean(p_error)),
        "expected_brier": float(np.mean([
            r["true_probability_expected_brier"] for r in points])),
    }
    for level in (.5, .95):
        accepted = [r for r in points
                    if r["posterior_feasibility_probability"] >= level]
        result[f"posterior_at_least_{level:g}"] = {
            "accepted": len(accepted), "not_accepted": len(points) - len(accepted),
            "false_acceptance": sum(not r["true_feasible"] for r in accepted),
            "severe_false_acceptance": sum(
                r["true_event_probability"] > .10 for r in accepted),
            "true_feasible_coverage": sum(r["true_feasible"] for r in accepted),
            "true_feasible_total": safe_true,
        }
    if realized_events is not None:
        result["realized_next_event_brier"] = float(np.mean([
            (r["mean_event_probability"] - event) ** 2
            for r, event in zip(points, realized_events)]))
    return result


def score():
    path = OUTPUT / "predictions.json"
    predictions = json.loads(path.read_text(encoding="utf-8"))
    if len(predictions["states"]) != predictions["planned_states"]:
        raise ValueError("all fixed states must have predictions or a numerical failure")
    result = {"purpose": "post-prediction evaluator scoring on opened development panel",
              "new_physical_responses": 0, "states": [], "aggregates": {}}
    for state in predictions["states"]:
        if "numerical_failure" in state:
            result["states"].append(state)
            continue
        benchmark = TanTailShapeStandardizedBenchmark(state["problem"])
        next_points = _score_points([state["next_action"]], benchmark)
        front_points = _score_points(state["full_first_axis_front_slice"], benchmark)
        next_event = _next_event(Path(state["source"]) / "responses.jsonl",
                                 state["checkpoint"],
                                 tuple(state["next_action"]["design"]))
        result["states"].append({
            "problem": state["problem"], "source_seed": state["source_seed"],
            "checkpoint": state["checkpoint"],
            "next_action": {**next_points[0], "realized_next_event": next_event},
            "full_first_axis_front_slice": front_points,
        })
    for cohort in ("RZDT1", "RZDT2", "RZDT5", "overall"):
        subset = [row for row in result["states"]
                  if "numerical_failure" not in row
                  and (cohort == "overall" or row["problem"] == cohort)]
        if not subset:
            continue
        next_points = [row["next_action"] for row in subset]
        front_points = [point for row in subset
                        for point in row["full_first_axis_front_slice"]]
        result["aggregates"][cohort] = {
            "states_scored": len(subset),
            "next_action": _aggregate(next_points, realized_events=[
                row["realized_next_event"] for row in next_points]),
            "full_first_axis_front_slice": _aggregate(front_points),
        }
    result["numerical_failures"] = sum(
        "numerical_failure" in row for row in predictions["states"])
    result["numerical_rejections"] = sum(
        sum(chain["numerical_rejections"] for chain in row["chains"])
        for row in predictions["states"] if "numerical_failure" not in row)
    output = OUTPUT / "scores.json"
    if output.exists():
        raise FileExistsError(output)
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("predict", "score"))
    stage = parser.parse_args().stage
    result = globals()[stage]()
    print(json.dumps({"stage": stage, "states": len(result["states"]),
                      "new_physical_responses": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
