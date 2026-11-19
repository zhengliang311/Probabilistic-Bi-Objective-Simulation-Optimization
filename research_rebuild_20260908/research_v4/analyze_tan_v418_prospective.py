"""Independent post-run scoring of the v4.18 192-response Tan experiment.

All response, decision, shadow, and recommendation records are checked before
analytic Tan truth is queried. Validation outcomes below are exact binomial
expectations under the benchmark, not physically executed validation.
"""

import argparse
from collections import Counter
from itertools import product
import json
from math import isfinite
from pathlib import Path

import numpy as np
from scipy.special import ndtri
from scipy.stats import binom

from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import hypervolume_2d, validation_cutoff


PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026100419, 2026100420)
PROBLEM_CODES = {"RZDT1": 1, "RZDT2": 2, "RZDT5": 5}
RESPONSE_STREAM = 20261111
ACTION_STREAM = 20261112
PANEL_STREAM = 20261113
GEOMETRY_STREAM = 20261114
TERMINAL_STREAM = 20261115
ARM_SEED_CODE = 9
CHECKPOINTS = (128, 160, 192)
ALPHA = .05
SEVERE = .10
N_VALIDATION = 512
K = 8
CUTOFF = validation_cutoff(N_VALIDATION, ALPHA, .05, K)
Z95 = float(ndtri(.95))
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_v418_prospective_20261111"


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(
        encoding="utf-8").splitlines()]


def _axis(problem):
    return [[first, 0, 0, 0, 0] for first in
            (range(31) if problem == "RZDT5" else range(101))]


def _shadow(record, *, phase, arm, n_train, expected_designs, seen, label):
    points = record["points"]
    if (record["phase"] != phase or record["arm"] != arm
            or record["training_responses"] != n_train
            or [point["design"] for point in points] != expected_designs
            or record["selected_design"] !=
            (expected_designs[0] if phase == "query" else None)):
        raise ValueError(f"{label}: shadow state differs from response prefix")
    for point in points:
        if point["visited"] != (tuple(point["design"]) in seen):
            raise ValueError(f"{label}: visited status differs")
        for name in ("G0", "G1"):
            values = point[name]
            if (not all(isfinite(float(values[key])) for key in
                        ("p_hat", "Q", "mean_q95"))
                    or not -1e-12 <= values["p_hat"] <= 1. + 1e-12
                    or not -1e-12 <= values["Q"] <= 1. + 1e-12):
                raise ValueError(f"{label}: invalid {name} prediction")


def _recommendation(record, *, rows, problem, seed, checkpoint, reference):
    visited = list(dict.fromkeys(tuple(row["design"]) for row in rows))
    designs = [list(point) for point in visited]
    indices = record["recommended_indices"]
    if (record["checkpoint"] != checkpoint
            or record["training_responses"] != checkpoint
            or record["problem_code"] != PROBLEM_CODES[problem]
            or record["geometry_seed"] != seed
            or record["reference"] != reference
            or record["terminal_stream"] != TERMINAL_STREAM
            or record["selection_paths"] != 2048
            or record["max_selected"] != K
            or record["nominal_validation_replications"] != N_VALIDATION
            or record["validation_cutoff_used_in_working_rule"] != CUTOFF
            or record["new_physical_calls"] != 0
            or record["response_prefix"] != rows
            or record["visited_designs"] != designs
            or len(indices) > K or len(set(indices)) != len(indices)
            or any(type(index) is not int or not 0 <= index < len(designs)
                   for index in indices)
            or record["recommended_designs"] != [designs[index] for index in indices]):
        raise ValueError(f"{problem}/{seed}/{checkpoint}: recommendation differs from prefix")


def _decision(decision, *, call, seen, protocol, problem, seed):
    design = decision["selected_design"]
    index = decision["selected_pool_index"]
    pool = decision["candidate_pool"]
    kind = "repeat" if tuple(design) in seen else "new"
    acquisition = decision["acquisition"]
    eligible = {(row["action_index"], row["type"])
                for row in decision["actions"]}
    if acquisition["fallback_triggered"]:
        consistent = (acquisition["acquisition"] == "all_zero_paired_scalarization"
                      and acquisition["fallback_design"] == design
                      and acquisition["all_zero_paired_evidence"][
                          "all_paired_gains_exactly_zero"])
    else:
        consistent = (acquisition["acquisition"] == "knowledge_gradient"
                      and (index, kind) in eligible)
    if (decision["arm"] != "sequential" or decision["calls_before"] != call-1
            or decision["selected_type"] != kind or decision["policy"] != "G0"
            or decision["settings"] != protocol["settings"]
            or not 0 <= index < len(pool) or pool[index] != design
            or not consistent
            or decision["response_stream"] != RESPONSE_STREAM
            or decision["action_stream"] != ACTION_STREAM
            or decision["physical_code"] != 1
            or decision["arm_seed"] != seed*10+ARM_SEED_CODE
            or decision["problem_code"] != PROBLEM_CODES[problem]
            or decision["geometry_seed"] != seed):
        raise ValueError(f"{problem}/{seed}: decision {call} differs from protocol")


def _preflight(output_root):
    root = Path(output_root)
    completion = _read(root / "completion.json")
    if (completion["actual_physical_calls"] != 1152
            or completion["unresolved_attempts"] != 0):
        raise ValueError("incomplete physical-call ledger")
    blocks = []
    for problem, seed in product(PROBLEMS, SEEDS):
        block = root / f"{problem}_{seed}"
        protocol, geometry = _read(block / "protocol.json"), _read(block / "geometry.json")
        if (protocol["problem"] != problem or protocol["geometry_seed"] != seed
                or protocol["regime"] != "heteroscedastic_gaussian"
                or protocol["response_stream"] != RESPONSE_STREAM
                or protocol["action_stream"] != ACTION_STREAM
                or protocol["panel_stream"] != PANEL_STREAM
                or protocol["geometry_stream"] != GEOMETRY_STREAM
                or protocol["terminal_stream"] != TERMINAL_STREAM
                or protocol["action_arm_seed_code"] != ARM_SEED_CODE
                or protocol["settings"]["selection_paths"] != 128
                or protocol["settings"]["fantasies"] != 8
                or protocol["settings"]["evaluation_paths"] != 2048):
            raise ValueError(f"{block}: protocol differs from fixed experiment")
        initial, schedule, panel = (geometry[key] for key in
                                    ("initial_designs", "schedule", "panel"))
        axis = _axis(problem)
        if (len(initial) != 16 or len(set(map(tuple, initial))) != 16
                or len(schedule) != 128
                or Counter(map(tuple, schedule)) !=
                {tuple(design): 8 for design in initial}
                or len(panel) != 256 or len(set(map(tuple, panel))) != 256
                or set(map(tuple, panel)) &
                (set(map(tuple, initial)) | set(map(tuple, axis)))):
            raise ValueError(f"{block}: fixed geometry differs")
        shared_dir, sequential_dir = block / "shared", block / "sequential"
        shared = _jsonl(shared_dir / "responses.jsonl")
        if (len(shared) != 128 or list(shared_dir.glob("pending_*.json"))
                or list(shared_dir.glob("failure_*.json"))):
            raise ValueError(f"{block}: shared responses incomplete")
        for call, (design, row) in enumerate(zip(schedule, shared), 1):
            if (row["call"] != call or row["design"] != design
                    or len(row["response"]) != 3
                    or not all(isfinite(float(v)) for v in row["response"])):
                raise ValueError(f"{block}: shared response {call} differs")
        seen = set(map(tuple, initial))
        shared_shadow = _read(shared_dir / "shadow_128.json")
        _shadow(shared_shadow, phase="checkpoint", arm="shared", n_train=128,
                expected_designs=[*axis, *panel], seen=seen, label=f"{block}/128")
        recommendations = {128: _read(shared_dir / "recommendation_128.json")}
        _recommendation(recommendations[128], rows=shared, problem=problem,
                        seed=seed, checkpoint=128, reference=protocol["reference"])
        if (list(sequential_dir.glob("pending_*.json"))
                or list(sequential_dir.glob("failure_*.json"))
                or len(list(sequential_dir.glob("response_*.json"))) != 64):
            raise ValueError(f"{block}: sequential response ledger differs")
        rows = list(shared)
        actions, shadows = [], {128: shared_shadow}
        for call in range(129, 193):
            decision = _read(sequential_dir / f"decision_{call}.json")
            _decision(decision, call=call, seen=seen, protocol=protocol,
                      problem=problem, seed=seed)
            query = _read(sequential_dir / f"shadow_{call}.json")
            design = decision["selected_design"]
            _shadow(query, phase="query", arm="sequential", n_train=call-1,
                    expected_designs=[design], seen=seen,
                    label=f"{block}/shadow_{call}")
            response = _read(sequential_dir / f"response_{call}.json")
            if (response["call"] != call or response["design"] != design
                    or response["response_stream"] != RESPONSE_STREAM
                    or response["physical_code"] != 1
                    or len(response["response"]) != 3
                    or not all(isfinite(float(v)) for v in response["response"])):
                raise ValueError(f"{block}: response {call} differs")
            rows.append({key: response[key] for key in ("call", "design", "response")})
            seen.add(tuple(design))
            actions.append({"decision": decision, "shadow": query,
                            "response": response})
            if call in (160, 192):
                snapshot = _read(sequential_dir / f"shadow_terminal_{call}.json")
                _shadow(snapshot, phase="checkpoint", arm="sequential",
                        n_train=call, expected_designs=[*axis, *panel], seen=seen,
                        label=f"{block}/shadow_terminal_{call}")
                shadows[call] = snapshot
                recommendation = _read(sequential_dir / f"recommendation_{call}.json")
                _recommendation(recommendation, rows=rows, problem=problem,
                                seed=seed, checkpoint=call,
                                reference=protocol["reference"])
                recommendations[call] = recommendation
        blocks.append({"problem": problem, "geometry_seed": seed,
                       "protocol": protocol, "initial": shared,
                       "axis": axis, "panel": panel,
                       "actions": actions, "shadows": shadows,
                       "recommendations": recommendations})
    return blocks


def _risk_score(points, benchmark):
    if not points:
        return {"designs": 0, "true_feasible": 0, "models": {}}
    designs = [tuple(point["design"]) for point in points]
    true_p = np.asarray([benchmark.violation_probability(design)
                         for design in designs])
    true_q95 = np.asarray([benchmark.mean_response(design)[2]
                           + Z95*benchmark.noise_scale(design)
                           for design in designs])
    feasible, severe = true_p <= ALPHA, true_p > SEVERE
    models = {}
    for name in ("G0", "G1"):
        p = np.asarray([point[name]["p_hat"] for point in points])
        q = np.asarray([point[name]["Q"] for point in points])
        q95 = np.asarray([point[name]["mean_q95"] for point in points])

        def classification(accepted):
            return {"accepted": int(accepted.sum()),
                    "true_feasible_covered": int((accepted & feasible).sum()),
                    "false_accepted": int((accepted & ~feasible).sum()),
                    "severe_false_accepted": int((accepted & severe).sum())}

        models[name] = {
            "physical_probability_mae": float(np.mean(np.abs(p-true_p))),
            "conditional_q95_mae": float(np.mean(np.abs(q95-true_q95))),
            "conditional_q95_bias": float(np.mean(q95-true_q95)),
            "p_hat_at_most_005": classification(p <= ALPHA),
            "posterior_Q_at_least_095": classification(q >= .95),
        }
    return {"designs": len(points), "true_feasible": int(feasible.sum()),
            "true_severely_unsafe": int(severe.sum()), "models": models}


def _hv(designs, benchmark, reference):
    return float(hypervolume_2d(
        [benchmark.mean_response(design)[:2] for design in designs
         if benchmark.violation_probability(design) <= ALPHA], reference))


def _expected_hv(items, reference):
    """Expected union of independently retained feasible 2D rectangles."""
    if not items:
        return 0.
    xs = sorted({x for x, _, _ in items} | {reference[0]})
    area = 0.
    for left, right in zip(xs[:-1], xs[1:]):
        survival, height = 1., 0.
        for y, retain in sorted((y, retain) for x, y, retain in items
                                if x <= left and y < reference[1]):
            height += (reference[1]-y)*retain*survival
            survival *= 1.-retain
        area += (right-left)*height
    return float(area)


def _retained_items(designs, benchmark, reference):
    items = []
    for design in designs:
        p = benchmark.violation_probability(design)
        y = benchmark.mean_response(design)[:2]
        if p <= ALPHA and y[0] < reference[0] and y[1] < reference[1]:
            items.append((float(y[0]), float(y[1]),
                          float(binom.cdf(CUTOFF, N_VALIDATION, p))))
    return items


def _checkpoint_score(recommendation, rows, benchmark, reference, front_hv):
    visited = [tuple(design) for design in recommendation["visited_designs"]]
    chosen = [tuple(design) for design in recommendation["recommended_designs"]]
    visited_hv = _hv(visited, benchmark, reference) / front_hv
    selected_hv = _hv(chosen, benchmark, reference) / front_hv
    selected_items = _retained_items(chosen, benchmark, reference)
    all_items = _retained_items(visited, benchmark, reference)
    selected_expectation = _expected_hv(selected_items, reference) / front_hv
    upper_expectation = _expected_hv(all_items, reference) / front_hv
    if selected_expectation > upper_expectation + 1e-10:
        raise ValueError("recommended expectation exceeds all-visited capacity")
    return {
        "responses": len(rows), "unique_visited": len(visited),
        "visited_true_feasible_hv_ratio": visited_hv,
        "recommended_true_feasible_hv_ratio_before_validation": selected_hv,
        "recommended_count": len(chosen),
        "recommended_true_feasible_count": sum(
            benchmark.violation_probability(x) <= ALPHA for x in chosen),
        "recommended_severely_infeasible_count": sum(
            benchmark.violation_probability(x) > SEVERE for x in chosen),
        "recommended_expected_true_feasible_hv_ratio_after_validation":
            selected_expectation,
        "all_visited_no_size_limit_512rep_expected_hv_upper_ratio":
            upper_expectation,
        "recommended_designs": recommendation["recommended_designs"],
    }


def analyze(output_root=OUTPUT_ROOT):
    blocks = _preflight(output_root)
    results = []
    for block in blocks:
        benchmark = TanStressBenchmark(block["problem"],
                                       "heteroscedastic_gaussian")
        reference = block["protocol"]["reference"]
        front_hv = _hv(benchmark.reference_designs(), benchmark, reference)
        if front_hv <= 0.:
            raise ValueError("analytic true-feasible front has zero hypervolume")
        checkpoint_scores, risk_scores = {}, {}
        for checkpoint in CHECKPOINTS:
            rows = block["recommendations"][checkpoint]["response_prefix"]
            checkpoint_scores[str(checkpoint)] = _checkpoint_score(
                block["recommendations"][checkpoint], rows, benchmark,
                reference, front_hv)
            points = block["shadows"][checkpoint]["points"]
            axis_len = len(block["axis"])
            risk_scores[str(checkpoint)] = {
                "axis_unvisited": _risk_score(
                    [p for p in points[:axis_len] if not p["visited"]], benchmark),
                "panel_unvisited": _risk_score(
                    [p for p in points[axis_len:] if not p["visited"]], benchmark),
                "axis_visited": _risk_score(
                    [p for p in points[:axis_len] if p["visited"]], benchmark),
                "panel_visited": _risk_score(
                    [p for p in points[axis_len:] if p["visited"]], benchmark),
            }
        actions = block["actions"]
        decisions = [entry["decision"] for entry in actions]
        seen = {tuple(row["design"]) for row in block["initial"]}
        action_rows = []
        for entry in actions:
            design = tuple(entry["decision"]["selected_design"])
            true_p = benchmark.violation_probability(design)
            action_rows.append({"call": entry["response"]["call"],
                                "design": list(design),
                                "selected_type": entry["decision"]["selected_type"],
                                "true_p": true_p,
                                "observed_violation": entry["response"]["response"][2] > 0})
            seen.add(design)
        compute = {part: float(sum(decision["seconds"].get(part, 0.)
                                   for decision in decisions))
                   for part in ("fit", "candidate", "selection", "evaluation")}
        compute["total"] = sum(compute.values())
        results.append({
            "problem": block["problem"], "geometry_seed": block["geometry_seed"],
            "analytic_true_feasible_front_hv": front_hv,
            "checkpoints": checkpoint_scores, "risk_checkpoints": risk_scores,
            "selected_query_risk": _risk_score(
                [entry["shadow"]["points"][0] for entry in actions], benchmark),
            "new_physical_calls": sum(row["selected_type"] == "new"
                                      for row in action_rows),
            "repeat_physical_calls": sum(row["selected_type"] == "repeat"
                                         for row in action_rows),
            "physical_queries_true_p_above_005": sum(row["true_p"] > ALPHA
                                                      for row in action_rows),
            "physical_queries_true_p_above_010": sum(row["true_p"] > SEVERE
                                                      for row in action_rows),
            "observed_violations": sum(row["observed_violation"]
                                       for row in action_rows),
            "all_zero_kg_fallback_decisions": sum(
                d["acquisition"]["fallback_triggered"] for d in decisions),
            "zero_terminal_support_decisions": sum(
                not d["terminal_support"]["indices"] for d in decisions),
            "zero_objective_reference_path_support_decisions": sum(
                d["objective_reference_path_support"]["paths_with_any_candidate"] == 0
                for d in decisions),
            "decision_compute_seconds": compute,
            "actions": action_rows,
        })
    return {"physical_calls": 1152, "shared_initial_calls": 6*128,
            "sequential_extension_calls": 6*64,
            "effective_calls_per_block": 192,
            "actual_independent_terminal_validation_calls": 0,
            "analytic_binomial_validation_replications_per_design": N_VALIDATION,
            "validation_cutoff": CUTOFF, "blocks": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()
    result = analyze(args.output_root)
    if args.json_output:
        with args.json_output.open("x", encoding="utf-8") as handle:
            json.dump(result, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    print(json.dumps({"blocks": len(result["blocks"]),
                      "physical_calls": result["physical_calls"],
                      "expected_validated_hv_192": [round(
                          row["checkpoints"]["192"][
                              "recommended_expected_true_feasible_hv_ratio_after_validation"], 4)
                          for row in result["blocks"]]}))


if __name__ == "__main__":
    main()
