"""Prequential risk scores on independently simulated fixed Tan stress paths.

The old response history determines only the design schedule. Every fitted
model uses a strict prefix of the new stress responses; analytic probabilities
are consulted only after all arm predictions have been recorded in memory.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr, ndtri

from .analyze_tan_prequential_constraint_risk import _read_events, _scores
from .analyze_tan_prospective_panel import _resolve
from .analyze_tan_risk_aware_action import _check_arm
from .continuous_constraint_risk import fit_constraint_risk
from .fixed_search import write_json
from .risk_model import fit_risk
from .sequential_kg_search import _posterior_risk_feasibility
from .tan_stress_benchmarks import TanStressBenchmark


def _group_events(rows, domain):
    groups = {}
    for design, _, event in rows:
        if design not in groups:
            groups[design] = [0, 0]
        groups[design][0] += 1
        groups[design][1] += event
    points = list(groups)
    return (np.asarray([domain.normalize(x) for x in points]),
            np.asarray([groups[x][0] for x in points]),
            np.asarray([groups[x][1] for x in points]))


def _read_stress_arm(source):
    source = Path(source)
    protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    problem, seed, regime = (protocol[key] for key in ("problem", "seed", "regime"))
    benchmark = TanStressBenchmark(problem, regime)
    old_source = _resolve(protocol["source"])
    _check_arm(old_source, problem, seed, protocol.get("source_rule", "blind"))
    old_rows, _ = _read_events(old_source, benchmark.domain)
    rows = []
    with (source / "responses.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            event = json.loads(line)
            index = len(rows)
            if (index >= 257 or event["call"] != index + 1 or
                    event["design"] != list(old_rows[index][0]) or
                    len(event["response"]) != 3):
                raise ValueError(f"{source}: stress response does not match fixed schedule")
            design = tuple(event["design"])
            g = float(event["response"][2])
            if not np.isfinite(g):
                raise ValueError(f"{source}: nonfinite constraint response")
            rows.append((design, g, int(g > 0)))
    if len(rows) != 257:
        raise ValueError(f"{source}: expected 257 complete responses; got {len(rows)}")
    return benchmark, protocol, rows


def _predict(rows, index, design, amplitude, domain):
    prefix = rows[:index]
    x, counts, events = _group_events(prefix, domain)
    binary = fit_risk(x, counts, events, residual=False,
                      fixed_feature_amplitude=amplitude)
    if binary.diagnostics["training_observations"] != index:
        raise ValueError("binary model did not use the strict response prefix")
    designs = [point for point, _, _ in prefix]
    continuous = fit_constraint_risk(
        np.asarray([domain.normalize(point) for point in designs]),
        designs, np.asarray([g for _, g, _ in prefix]),
        residual=False, heteroscedastic=False)
    query = np.asarray([domain.normalize(design)])
    bp = binary.predict(query)
    gp = continuous.predict(query)
    variance = float(gp["latent_variance"][0])
    sigma = float(np.sqrt(gp["noise_variance"][0]))
    mean = float(gp["mean"][0])
    cutoff = ndtri(.05) * sigma
    q_g = (float(ndtr((cutoff - mean) / np.sqrt(variance))) if variance > 0
           else float(mean <= cutoff))
    return {"event_probit": float(bp["probability"][0]),
            "continuous_g_gaussian": float(gp["probability"][0]),
            "event_probit_posterior_feasibility":
                float(_posterior_risk_feasibility(bp, .05)[0]),
            "continuous_g_posterior_feasibility": q_g}


def _feasibility_scores(records, label, *, boundary=False):
    selected = [row for row in records if not boundary or row["chance_boundary"]]
    if not selected:
        return None
    predicted = np.asarray([row["predictions"][label] >= .5 for row in selected])
    truth = np.asarray([row["true_chance_feasible"] for row in selected])
    return {"responses": len(selected), "predicted_safe": int(predicted.sum()),
            "true_safe": int(truth.sum()),
            "false_safe": int((predicted & ~truth).sum()),
            "false_excluded": int((~predicted & truth).sum())}


def analyze_arm(source):
    benchmark, protocol, rows = _read_stress_arm(source)
    x, counts, events = _group_events(rows[:128], benchmark.domain)
    amplitude = fit_risk(x, counts, events, residual=False).diagnostics[
        "selected_feature_amplitude"]
    seen = {point for point, _, _ in rows[:128]}
    tests = []
    for index in range(128, len(rows)):
        design, g, event = rows[index]
        if design not in seen:
            tests.append({"call": index + 1, "design": list(design), "g": g,
                          "event": event, "predictions": _predict(
                              rows, index, design, amplitude, benchmark.domain)})
        seen.add(design)
    # All predictions exist before evaluator-only truth is consulted.
    for test in tests:
        probability = benchmark.violation_probability(test["design"])
        test["true_violation_probability"] = probability
        test["true_chance_feasible"] = probability <= .05
        test["chance_boundary"] = .025 <= probability <= .10
    models = ("event_probit", "continuous_g_gaussian")
    decisions = ("event_probit_posterior_feasibility",
                 "continuous_g_posterior_feasibility")
    return {"problem": protocol["problem"], "seed": protocol["seed"],
            "regime": protocol["regime"], "source": str(source),
            "new_physical_responses": len(rows), "first_visit_tests": len(tests),
            "feature_amplitude_from_initialization": amplitude,
            "models": {name: {"all": _scores(tests, name),
                              "chance_boundary": _scores(tests, name, boundary=True)}
                       for name in models},
            "posterior_feasibility": {
                name: {"all": _feasibility_scores(tests, name),
                       "chance_boundary": _feasibility_scores(tests, name, boundary=True)}
                for name in decisions},
            "predictions": tests}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = analyze_arm(args.input)
    write_json(args.output, result)
    print(json.dumps({"output": str(args.output), "first_visit_tests":
                      result["first_visit_tests"], "models": result["models"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
