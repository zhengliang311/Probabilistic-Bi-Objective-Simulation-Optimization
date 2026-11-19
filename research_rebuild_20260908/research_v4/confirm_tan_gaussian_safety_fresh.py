"""Independent fixed-path response check of frozen B/G0/G1 safety rules.

``generate`` writes both checkpoint forecasts before their next responses.
``score`` alone calls evaluator-only analytic truth, after all arms complete.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from .analyze_tan_stress_prequential import _group_events
from .continuous_constraint_risk import fit_constraint_risk
from .diagnose_tan_gaussian_posterior_safety import conditional_safe_probability
from .fixed_search import write_json
from .risk_model import fit_risk
from .run_tan_stress_fixed_sequences import (
    PROBLEM_CODE, _fixed_designs, _source_from_manifest)
from .run_tan_tail_shape_fixed_sequences import MANIFEST, arms
from .tan_stress_benchmarks import TanStressBenchmark
from .tan_tail_shape_standardized_benchmarks import TanTailShapeStandardizedBenchmark


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs/tan_gaussian_safety_fresh_20260929"
STREAM = 20260929
TOTAL_CALLS = 193
ALPHA = .05
REGIME_CODE = {
    "heteroscedastic_gaussian": 1,
    "heteroscedastic_skew": 2,
    "heteroscedastic_weibull_shape_standardized": 4,
}
METHODS = ("B", "G0", "G1")


def _benchmark(problem, regime):
    if regime == "heteroscedastic_weibull_shape_standardized":
        return TanTailShapeStandardizedBenchmark(problem)
    return TanStressBenchmark(problem, regime)


def _arm_dir(output, problem, seed, regime):
    return Path(output) / "arms" / f"{problem}_{seed}_{regime}"


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _forecast_state(rows, designs, checkpoint, benchmark):
    """Fit only rows 1..D, predict the D+1 design and fixed front slice."""
    domain = benchmark.domain
    history = [(tuple(row["design"]), row["response"][2],
                int(row["response"][2] > 0.)) for row in rows]
    if len(history) != checkpoint:
        raise ValueError("forecast requires the exact response prefix")
    targets = [designs[checkpoint],
               *((i, 0, 0, 0, 0) for i in domain.levels[0])]
    query = np.asarray([domain.normalize(point) for point in targets])

    x0, n0, b0 = _group_events(history[:128], domain)
    amplitude = fit_risk(x0, n0, b0, residual=False).diagnostics[
        "selected_feature_amplitude"]
    x, counts, events = _group_events(history, domain)
    binary = fit_risk(x, counts, events, residual=False,
                      fixed_feature_amplitude=amplitude)
    if binary.diagnostics["training_observations"] != checkpoint:
        raise ValueError("B fit crossed the response prefix")
    bp = binary.predict(query)
    models = {"B": {
        "event_probability": bp["probability"],
        "plug_in_event_probability": ndtr(bp["latent_mean"]),
        "posterior_safe_probability": conditional_safe_probability(
            bp["latent_mean"], bp["latent_variance"], ndtri(ALPHA)),
        "latent_mean": bp["latent_mean"],
        "latent_variance": bp["latent_variance"],
    }}
    response_x = np.asarray([domain.normalize(point) for point, _, _ in history])
    g = np.asarray([value for _, value, _ in history])
    for name, heterogeneous in (("G0", False), ("G1", True)):
        fitted = fit_constraint_risk(
            response_x, [point for point, _, _ in history], g,
            residual=False, heteroscedastic=heterogeneous)
        if fitted.diagnostics["training_replicates"] != checkpoint:
            raise ValueError(f"{name} fit crossed the response prefix")
        gp = fitted.predict(query)
        sigma = np.sqrt(gp["noise_variance"])
        models[name] = {
            "event_probability": gp["probability"],
            "plug_in_event_probability": gp["plug_in_probability"],
            "posterior_safe_probability": conditional_safe_probability(
                gp["mean"], gp["latent_variance"], -ndtri(.95) * sigma),
            "quantile_95": gp["mean"] + ndtri(.95) * sigma,
            "latent_mean": gp["mean"],
            "latent_variance": gp["latent_variance"],
            "fitted_noise_sd": sigma,
        }
    predictions = []
    for i, design in enumerate(targets):
        point_models = {name: {key: float(value[i]) for key, value in values.items()}
                        for name, values in models.items()}
        if not all(np.isfinite(list(values.values())).all()
                   for values in point_models.values()):
            raise ValueError("nonfinite forecast")
        predictions.append({"design": list(design), "models": point_models})
    return {"checkpoint": checkpoint, "training_responses": checkpoint,
            "next_call": checkpoint + 1,
            "feature_amplitude_initial_128": float(amplitude),
            "next_action": predictions[0],
            "full_first_axis_front_slice": predictions[1:]}


def _responses(path, designs):
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    if (len(rows) > TOTAL_CALLS or any(row["call"] != i + 1 or
            tuple(row["design"]) != designs[i] or
            len(row["response"]) != 3 or
            not np.isfinite(row["response"]).all()
            for i, row in enumerate(rows))):
        raise ValueError("saved responses do not match the fixed schedule")
    return rows


def _simulate_until(rows, end, designs, benchmark, problem, seed, regime, arm_dir):
    if (arm_dir / "failed_calls.jsonl").exists():
        raise RuntimeError("failed physical call requires separate accounting")
    with (arm_dir / "responses.jsonl").open("a", encoding="utf-8") as out:
        for index in range(len(rows), end):
            call = index + 1
            rng = np.random.default_rng(np.random.SeedSequence(
                [STREAM, PROBLEM_CODE[problem], seed, REGIME_CODE[regime], call]))
            try:
                response = benchmark.make_simulator(rng)(designs[index])
                if len(response) != 3 or not np.isfinite(response).all():
                    raise ValueError("simulator did not return a finite full vector")
            except Exception as exc:
                with (arm_dir / "failed_calls.jsonl").open("a", encoding="utf-8") as failed:
                    failed.write(json.dumps({"call": call, "design": designs[index],
                                             "error": repr(exc)}) + "\n")
                raise
            row = {"call": call, "design": list(designs[index]),
                   "response": [float(value) for value in response]}
            out.write(json.dumps(row) + "\n")
            out.flush()
            rows.append(row)


def run_arm(problem, seed, regime, output=OUTPUT, manifest=MANIFEST):
    benchmark = _benchmark(problem, regime)
    source = _source_from_manifest(manifest, problem, seed, "feasible")
    designs = _fixed_designs(source, problem, seed, benchmark.domain, "feasible")
    arm_dir = _arm_dir(output, problem, seed, regime)
    arm_dir.mkdir(parents=True, exist_ok=True)
    protocol_path = arm_dir / "protocol.json"
    protocol = {"problem": problem, "source_seed": seed, "regime": regime,
                "source": str(source), "response_stream": STREAM,
                "total_calls": TOTAL_CALLS,
                "seed_scheme": "SeedSequence([stream, problem_code, source_seed, regime_code, one_based_call])"}
    if protocol_path.exists():
        if _read(protocol_path) != protocol:
            raise ValueError("arm protocol changed")
    else:
        write_json(protocol_path, protocol)
    rows = _responses(arm_dir / "responses.jsonl", designs)
    for checkpoint in (128, 192):
        prediction_path = arm_dir / f"D{checkpoint}.json"
        if len(rows) > checkpoint and not prediction_path.exists():
            raise ValueError("next response exists without its pre-response forecast")
        _simulate_until(rows, checkpoint, designs, benchmark, problem, seed,
                        regime, arm_dir)
        if not prediction_path.exists():
            prediction = _forecast_state(rows, designs, checkpoint, benchmark)
            write_json(prediction_path, prediction)
    _simulate_until(rows, TOTAL_CALLS, designs, benchmark, problem, seed,
                    regime, arm_dir)
    result = {"problem": problem, "source_seed": seed, "regime": regime,
              "completed_physical_responses": len(rows), "failed_calls": 0,
              "checkpoints": [128, 192]}
    write_json(arm_dir / "summary.json", result)
    return result


def generate(output=OUTPUT, manifest=MANIFEST):
    planned = [(problem, seed, regime) for problem, seed in arms(manifest)
               for regime in REGIME_CODE]
    summaries = []
    for problem, seed, regime in planned:
        summaries.append(run_arm(problem, seed, regime, output, manifest))
        print(json.dumps(summaries[-1]), flush=True)
    result = {"response_stream": STREAM, "planned_arms": len(planned),
              "completed_arms": len(summaries),
              "completed_physical_responses": sum(
                  row["completed_physical_responses"] for row in summaries),
              "failed_calls": sum(row["failed_calls"] for row in summaries)}
    write_json(Path(output) / "generation_summary.json", result)
    return result


def _truth_quantile(benchmark, design):
    if hasattr(benchmark, "chance_margin"):
        return float(benchmark.chance_margin(design))
    return float(benchmark._chance_margin(design))


def _score_points(points):
    true_p = np.asarray([point["true_event_probability"] for point in points])
    true_q = np.asarray([point["true_quantile_95"] for point in points])
    feasible = true_p <= ALPHA
    result = {"entries": len(points),
              "independent_arm_clusters": len({point["arm"] for point in points}),
              "unique_physical_designs": len({tuple(point["design"]) for point in points}),
              "true_feasible": int(feasible.sum()), "models": {}}
    for name in METHODS:
        values = [point["models"][name] for point in points]
        p = np.asarray([value["event_probability"] for value in values])
        safe = np.asarray([value["posterior_safe_probability"] >= .95
                           for value in values])
        model = {
            "event_probability_mae": float(np.mean(np.abs(p - true_p))),
            "expected_brier": float(np.mean(
                true_p * (1 - p) ** 2 + (1 - true_p) * p ** 2)),
            "posterior_safe_at_least_0.95": {
                "accepted": int(safe.sum()),
                "false_acceptance": int((safe & ~feasible).sum()),
                "severe_false_acceptance": int((safe & (true_p > .10)).sum()),
                "true_feasible_coverage": int((safe & feasible).sum()),
                "true_feasible_total": int(feasible.sum()),
            },
        }
        if all("next_event" in point for point in points):
            event = np.asarray([point["next_event"] for point in points])
            model["observed_next_event_brier"] = float(np.mean((p - event) ** 2))
        if name != "B":
            q = np.asarray([value["quantile_95"] for value in values])
            model["quantile_95_mae"] = float(np.mean(np.abs(q - true_q)))
        if name == "G0":
            plug_in = np.asarray([value["quantile_95"] <= 0 for value in values])
            model["physical_plug_in_q95_at_most_zero"] = {
                "accepted": int(plug_in.sum()),
                "false_acceptance": int((plug_in & ~feasible).sum()),
                "severe_false_acceptance": int((plug_in & (true_p > .10)).sum()),
                "true_feasible_coverage": int((plug_in & feasible).sum()),
                "true_feasible_total": int(feasible.sum()),
            }
        result["models"][name] = model
    return result


def score(output=OUTPUT, manifest=MANIFEST):
    output = Path(output)
    destination = output / "scores.json"
    if destination.exists():
        raise FileExistsError(destination)
    planned = [(problem, seed, regime) for problem, seed in arms(manifest)
               for regime in REGIME_CODE]
    if len(planned) != 18:
        raise ValueError("fixed 18-arm panel changed")
    # Check every prediction/response before opening any evaluator truth.
    saved = []
    for problem, seed, regime in planned:
        arm_dir = _arm_dir(output, problem, seed, regime)
        benchmark = _benchmark(problem, regime)
        source = _source_from_manifest(manifest, problem, seed, "feasible")
        designs = _fixed_designs(source, problem, seed, benchmark.domain, "feasible")
        rows = _responses(arm_dir / "responses.jsonl", designs)
        if len(rows) != TOTAL_CALLS or (arm_dir / "failed_calls.jsonl").exists():
            raise ValueError(f"incomplete or failed arm: {arm_dir}")
        states = [_read(arm_dir / f"D{d}.json") for d in (128, 192)]
        for state in states:
            checkpoint = state["checkpoint"]
            if (state["next_call"] != checkpoint + 1 or
                    state["training_responses"] != checkpoint or
                    state["next_action"]["design"] != list(designs[checkpoint])):
                raise ValueError("state identity or chronology differs")
        saved.append((problem, seed, regime, benchmark, rows, states))

    records = []
    for problem, seed, regime, benchmark, rows, states in saved:
        arm = f"{problem}_{seed}_{regime}"
        for state in states:
            checkpoint = state["checkpoint"]
            next_event = int(rows[checkpoint]["response"][2] > 0.)
            for panel in ("next_action", "full_first_axis_front_slice"):
                points = ([state[panel]] if panel == "next_action" else state[panel])
                for point in points:
                    p = benchmark.violation_probability(point["design"])
                    record = {"problem": problem, "source_seed": seed,
                              "regime": regime, "arm": arm, "checkpoint": checkpoint,
                              "panel": panel, "design": point["design"],
                              "models": point["models"],
                              "true_event_probability": float(p),
                              "true_quantile_95": _truth_quantile(
                                  benchmark, point["design"])}
                    if panel == "next_action":
                        record["next_event"] = next_event
                    records.append(record)
    groups = {}
    for regime in REGIME_CODE:
        for problem in PROBLEM_CODE:
            for panel in ("next_action", "full_first_axis_front_slice"):
                subset = [row for row in records if row["regime"] == regime and
                          row["problem"] == problem and row["panel"] == panel]
                groups[f"{regime}/{problem}/{panel}"] = _score_points(subset)
    overall = {panel: _score_points([row for row in records if row["panel"] == panel])
               for panel in ("next_action", "full_first_axis_front_slice")}
    per_arm = {f"{problem}_{seed}_{regime}": {
        panel: _score_points([row for row in records if
                              row["problem"] == problem and
                              row["source_seed"] == seed and
                              row["regime"] == regime and row["panel"] == panel])
        for panel in ("next_action", "full_first_axis_front_slice")}
        for problem, seed, regime in planned}
    result = {"purpose": "independent-response fixed-schedule predictive confirmation",
              "response_stream": STREAM, "completed_arms": len(planned),
              "completed_physical_responses": len(planned) * TOTAL_CALLS,
              "failed_calls": 0, "state_predictions": 2 * len(planned),
              "source_paths_reused_across_regimes": 6,
              "groups": groups, "overall": overall, "per_arm": per_arm,
              "records": records}
    write_json(destination, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("generate", "score"))
    args = parser.parse_args()
    result = globals()[args.stage]()
    print(json.dumps({key: result[key] for key in
                      ("completed_arms", "completed_physical_responses", "failed_calls")}),
          flush=True)


if __name__ == "__main__":
    main()
