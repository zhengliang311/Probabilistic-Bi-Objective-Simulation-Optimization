"""Pre-response quantile comparison on six independent Tan tail-shape arms.

Only saved responses are read. Analytic risk and quantiles are attached after
all six arms' first-visit predictions have been formed.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtri

from .analyze_tan_stress_prequential import _group_events, _predict
from .analyze_tan_stress_variance_fresh import _predict_heteroscedastic
from .constraint_tail_risk import (
    append_prequential_residual, initial_oof_standardized_residuals,
    tail_predict)
from .direct_g_quantile import fit_direct_g_quantile_95
from .fixed_search import write_json
from .risk_model import fit_risk
from .run_tan_stress_fixed_sequences import (
    TOTAL_CALLS, _existing_responses, _fixed_designs)
from .run_tan_tail_shape_fixed_sequences import (
    MANIFEST, OUTPUT_ROOT, REGIME, SEED_SCHEME, arm_dir, arms)
from .run_tan_tail_shape_standardized_fixed_sequences import (
    OUTPUT_ROOT as STANDARDIZED_OUTPUT_ROOT,
    REGIME as STANDARDIZED_REGIME,
    SEED_SCHEME as STANDARDIZED_SEED_SCHEME,
    arm_dir as standardized_arm_dir)
from .tan_tail_shape_benchmarks import TanTailShapeBenchmark
from .tan_tail_shape_standardized_benchmarks import TanTailShapeStandardizedBenchmark


ALPHA = .05
INTERPRETATION_LIMIT = (
    "The Weibull parameter s(x) is not the conditional standard deviation: "
    "SD(G|x) = s(x) sqrt(gamma(1+2/k(x)) - gamma(1+1/k(x))^2). "
    "Tail shape and actual conditional variance both vary in this panel.")
STANDARDIZED_INTERPRETATION_LIMIT = (
    "The physical conditional SD of G is s(x) at every design. Its conditional "
    "mean still varies with k(x) because the 95th quantile remains anchored at "
    "the original chance margin.")
PROBABILITY_NAMES = {
    "B": "event_probit",
    "G0": "continuous_g_gaussian",
    "G1": "continuous_g_heteroscedastic",
    "tail": "tail_event_probability",
}
QUANTILE_NAMES = {
    "G1": "g1_quantile_95",
    "tail": "tail_quantile_95",
    "direct": "direct_quantile_95",
}


def _read_arm(source, *, standardized=False):
    source = Path(source)
    protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    summary = json.loads((source / "summary.json").read_text(encoding="utf-8"))
    problem, seed = protocol["problem"], protocol["source_seed"]
    regime = STANDARDIZED_REGIME if standardized else REGIME
    seed_scheme = STANDARDIZED_SEED_SCHEME if standardized else SEED_SCHEME
    benchmark_class = (TanTailShapeStandardizedBenchmark if standardized
                       else TanTailShapeBenchmark)
    if (protocol["regime"] != regime or protocol["source_rule"] != "feasible"
            or protocol["seed_scheme"] != seed_scheme
            or protocol["total_calls"] != TOTAL_CALLS
            or any(summary[key] != protocol[key] for key in
                   ("problem", "source_seed", "regime", "source_rule", "source"))
            or summary["completed"] != TOTAL_CALLS or summary["remaining"] != 0):
        raise ValueError("tail-shape arm is not a completed fixed feasible sequence")
    benchmark = benchmark_class(problem)
    designs = _fixed_designs(Path(protocol["source"]), problem, seed,
                             benchmark.domain, "feasible")
    response_path = source / "responses.jsonl"
    if _existing_responses(response_path, designs, benchmark.domain) != TOTAL_CALLS:
        raise ValueError("tail-shape arm lacks 257 matched responses")
    rows = []
    with response_path.open(encoding="utf-8") as stream:
        for line, design in zip(stream, designs):
            g = float(json.loads(line)["response"][2])
            rows.append((design, g, int(g > 0)))
    return benchmark, protocol, rows


def _predict_arm(source, *, standardized=False):
    benchmark, protocol, rows = _read_arm(source, standardized=standardized)
    domain = benchmark.domain
    x, counts, events = _group_events(rows[:128], domain)
    amplitude = fit_risk(x, counts, events, residual=False).diagnostics[
        "selected_feature_amplitude"]
    initial = rows[:128]
    residuals = initial_oof_standardized_residuals(
        np.asarray([domain.normalize(design) for design, _, _ in initial]),
        [design for design, _, _ in initial],
        np.asarray([g for _, g, _ in initial]))
    seen = {design for design, _, _ in initial}
    records = []
    for index in range(128, len(rows)):
        design = rows[index][0]
        if design not in seen:
            predictions = _predict(rows, index, design, amplitude, domain)
            predictions.update(_predict_heteroscedastic(rows, index, design, domain))
            mean = predictions["heteroscedastic_mean"]
            scale = predictions["heteroscedastic_noise_scale"]
            tail = tail_predict(mean, scale, residuals)
            predictions.update({
                "g1_quantile_95": mean + ndtri(.95) * scale,
                "tail_quantile_95": float(tail["quantile_95"]),
                "tail_event_probability": float(tail["event_probability"]),
                "tail_residual_count": int(tail["residual_count"]),
            })
            prefix = rows[:index]
            direct = fit_direct_g_quantile_95(
                np.asarray([domain.normalize(point) for point, _, _ in prefix]),
                [point for point, _, _ in prefix],
                np.asarray([g for _, g, _ in prefix]), penalty=.001)
            if direct.diagnostics["training_responses"] != index:
                raise ValueError("direct quantile fit includes a response outside its prefix")
            predictions["direct_quantile_95"] = float(direct.predict(
                np.asarray([domain.normalize(design)]))["quantile_95"][0])
            g, event = rows[index][1:]
            records.append({"call": index + 1, "design": list(design),
                            "g": g, "event": event,
                            "predictions": predictions})
            residuals = append_prequential_residual(residuals, g, mean, scale)
        seen.add(design)
    return benchmark, {"problem": protocol["problem"], "seed": protocol["source_seed"],
                       "regime": protocol["regime"], "source": str(source),
                       "new_physical_responses_in_analysis": 0,
                       "source_physical_responses": len(rows),
                       "first_visit_tests": len(records),
                       "feature_amplitude_from_initialization": amplitude,
                       "initial_oof_residuals": len(initial),
                       "predictions": records}


def _summarize(records):
    if not records:
        return None
    observed = np.asarray([row["event"] for row in records], dtype=float)
    true_safe = np.asarray([row["true_chance_feasible"] for row in records], dtype=bool)
    true_risk = np.asarray([row["true_violation_probability"] for row in records])
    true_q95 = np.asarray([row["true_quantile_95"] for row in records])
    models = {}
    for label in ("B", "G0", "G1", "tail", "direct"):
        if label == "B":
            predicted_safe = np.asarray([
                row["predictions"]["event_probit_posterior_feasibility"] >= .5
                for row in records])
        elif label == "G0":
            predicted_safe = np.asarray([
                row["predictions"]["continuous_g_posterior_feasibility"] >= .5
                for row in records])
        elif label == "G1":
            predicted_safe = np.asarray([
                row["predictions"]["heteroscedastic_posterior_feasibility"] >= .5
                for row in records])
        else:
            qname = QUANTILE_NAMES[label]
            predicted_safe = np.asarray([
                row["predictions"][qname] <= 0 for row in records])
        model = {
            "false_safe": int(np.sum(predicted_safe & ~true_safe)),
            "severe_false_safe": int(np.sum(predicted_safe & (true_risk > .10))),
            "true_safe_covered": int(np.sum(predicted_safe & true_safe)),
            "predicted_safe": int(predicted_safe.sum()),
        }
        if label in PROBABILITY_NAMES:
            probability = np.asarray([
                row["predictions"][PROBABILITY_NAMES[label]] for row in records])
            clipped = np.clip(probability, 1e-15, 1 - 1e-15)
            model["event_log_loss"] = float(np.mean(-(
                observed * np.log(clipped) + (1 - observed) * np.log1p(-clipped))))
        if label in QUANTILE_NAMES:
            prediction = np.asarray([
                row["predictions"][QUANTILE_NAMES[label]] for row in records])
            error = prediction - true_q95
            residual = np.asarray([row["g"] for row in records]) - prediction
            model["quantile_95_mae"] = float(np.mean(np.abs(error)))
            model["pinball_95"] = float(np.mean(np.maximum(.95 * residual,
                                                         -.05 * residual)))
        models[label] = model
    return {"first_visits": len(records), "true_safe": int(true_safe.sum()),
            "true_unsafe": int((~true_safe).sum()), "models": models}


def analyze_panel(paths=None, *, standardized=False):
    if paths is None:
        directory = standardized_arm_dir if standardized else arm_dir
        paths = [directory(problem, seed) for problem, seed in arms(MANIFEST)]
    raw = [_predict_arm(path, standardized=standardized) for path in paths]
    identities = [(arm["problem"], arm["seed"]) for _, arm in raw]
    if len(set(identities)) != len(identities):
        raise ValueError("duplicate Tan tail-shape arm")
    # No evaluator truth is consulted until every arm's predictions exist.
    for benchmark, arm in raw:
        for record in arm["predictions"]:
            risk = benchmark.violation_probability(record["design"])
            record.update(true_violation_probability=risk,
                          true_chance_feasible=risk <= ALPHA,
                          true_quantile_95=benchmark.chance_margin(record["design"]))
        arm["summary"] = _summarize(arm["predictions"])
    groups = {"all": []}
    for _, arm in raw:
        groups["all"].extend(arm["predictions"])
        groups.setdefault(arm["problem"], []).extend(arm["predictions"])
    return {"purpose": "independent-response fixed-sequence quantile comparison",
            "interpretation_limit": (STANDARDIZED_INTERPRETATION_LIMIT if standardized
                                     else INTERPRETATION_LIMIT),
            "new_physical_responses_in_analysis": 0,
            "source_physical_responses": sum(
                arm["source_physical_responses"] for _, arm in raw),
            "summary": {key: _summarize(records) for key, records in groups.items()},
            "arms": [arm for _, arm in raw]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standardized", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    output = args.output or ((STANDARDIZED_OUTPUT_ROOT if args.standardized
                              else OUTPUT_ROOT) / "quantile_panel.json")
    if output.exists():
        raise FileExistsError(output)
    result = analyze_panel(standardized=args.standardized)
    write_json(output, result)
    print(json.dumps({"output": str(output), "arms": len(result["arms"]),
                      "first_visits": result["summary"]["all"]["first_visits"],
                      "source_physical_responses": result["source_physical_responses"],
                      "new_physical_responses_in_analysis": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
