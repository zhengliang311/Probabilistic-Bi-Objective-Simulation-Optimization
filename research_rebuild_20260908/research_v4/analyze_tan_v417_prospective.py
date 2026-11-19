"""Independent scoring of six fresh sequential versus fixed-eight G0 KG blocks.

All saved actions, responses, and pre-response risk predictions are checked
before this module constructs a benchmark or queries analytic truth. The score
is the visited-design set at 160 responses, not terminal recommendation quality.
"""

import argparse
from collections import Counter
from itertools import product
import json
from math import isfinite
from pathlib import Path

import numpy as np
from scipy.special import ndtri

from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import hypervolume_2d


PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
GEOMETRY_SEEDS = (2026100417, 2026100418)
ARMS = ("sequential", "fixed8")
ARM_CODES = {"sequential": 1, "fixed8": 2}
RESPONSE_STREAM = 20261101
ACTION_STREAM = 20261102
PANEL_STREAM = 20261103
GEOMETRY_STREAM = 20261104
ACTION_ARM_SEED_CODE = 9
ALPHA = .05
SEVERE = .10
Z95 = float(ndtri(.95))
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_v417_prospective_20261101"


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(
        encoding="utf-8").splitlines()]


def _finite_response(row):
    values = row["response"]
    return len(values) == 3 and all(isfinite(float(value)) for value in values)


def _shadow(record, *, phase, arm, n_train, expected_designs, seen, label):
    """Check only recorded prediction state and geometry, without truth."""
    points = record["points"]
    designs = [point["design"] for point in points]
    if (record["phase"] != phase or record["arm"] != arm
            or record["training_responses"] != n_train
            or designs != expected_designs
            or record["selected_design"] !=
            (expected_designs[0] if phase == "query" else None)):
        raise ValueError(f"{label}: shadow prediction differs from action/panel")
    for point in points:
        if point["visited"] != (tuple(point["design"]) in seen):
            raise ValueError(f"{label}: visited status differs from saved history")
        for model in ("G0", "G1"):
            values = point[model]
            if (not all(isfinite(float(values[key])) for key in
                        ("p_hat", "Q", "mean_q95"))
                    or not -1e-12 <= values["p_hat"] <= 1. + 1e-12
                    or not -1e-12 <= values["Q"] <= 1. + 1e-12):
                raise ValueError(f"{label}: invalid {model} risk prediction")


def _checkpoint(path, *, arm, n_train, axis, panel, seen):
    record = _read(path)
    _shadow(record, phase="checkpoint", arm=arm, n_train=n_train,
            expected_designs=[*axis, *panel], seen=seen, label=str(path))
    return record


def _preflight(output_root):
    """Validate all saved physical calls before any analytic evaluator exists."""
    root = Path(output_root)
    completion = _read(root / "completion.json")
    if (completion["actual_physical_calls"] != 1152
            or completion["unresolved_attempts"] != 0):
        raise ValueError("incomplete or unresolved physical-call ledger")
    blocks = []
    physical_ids = set()
    for problem, seed in product(PROBLEMS, GEOMETRY_SEEDS):
        block = root / f"{problem}_{seed}"
        protocol, geometry = _read(block / "protocol.json"), _read(block / "geometry.json")
        if (protocol["problem"] != problem or protocol["geometry_seed"] != seed
                or protocol["regime"] != "heteroscedastic_gaussian"
                or protocol["response_stream"] != RESPONSE_STREAM
                or protocol["action_stream"] != ACTION_STREAM
                or protocol["panel_stream"] != PANEL_STREAM
                or protocol["geometry_stream"] != GEOMETRY_STREAM
                or protocol["action_arm_seed_code"] != ACTION_ARM_SEED_CODE):
            raise ValueError(f"{block}: protocol differs from fixed comparison")
        initial, schedule, panel = (geometry[key] for key in
                                    ("initial_designs", "schedule", "panel"))
        if (len(initial) != 16 or len(set(map(tuple, initial))) != 16
                or len(schedule) != 128
                or Counter(map(tuple, schedule)) !=
                {tuple(design): 8 for design in initial}
                or len(panel) != 256 or len(set(map(tuple, panel))) != 256
                or set(map(tuple, panel)) & set(map(tuple, initial))):
            raise ValueError(f"{block}: initial allocation or panel differs")
        # The published first-coordinate grid is known before response data.
        axis = [[first, *([0] * 4)] for first in
                (range(31) if problem == "RZDT5" else range(101))]
        if set(map(tuple, panel)) & set(map(tuple, axis)):
            raise ValueError(f"{block}: random panel overlaps public axis")
        shared_dir = block / "shared"
        shared = _jsonl(shared_dir / "responses.jsonl")
        if (len(shared) != 128 or list(shared_dir.glob("pending_*.json"))
                or list(shared_dir.glob("failure_*.json"))):
            raise ValueError(f"{block}: shared initialization incomplete")
        for call, (design, row) in enumerate(zip(schedule, shared), 1):
            if (row["call"] != call or row["design"] != design
                    or not _finite_response(row)):
                raise ValueError(f"{block}: shared response {call} differs")
            physical_ids.add((problem, seed, 0, call))
        starting_seen = set(map(tuple, initial))
        shared_shadow = _checkpoint(shared_dir / "shadow_128.json", arm="shared",
                                    n_train=128, axis=axis, panel=panel,
                                    seen=starting_seen)
        arms = {}
        for arm in ARMS:
            folder = block / arm
            if (list(folder.glob("pending_*.json"))
                    or list(folder.glob("failure_*.json"))
                    or len(list(folder.glob("response_*.json"))) != 32):
                raise ValueError(f"{block}/{arm}: physical-call ledger differs")
            seen = set(starting_seen)
            actions = []
            starts = range(129, 161) if arm == "sequential" else range(129, 161, 8)
            for start in starts:
                decision = _read(folder / f"decision_{start}.json")
                design = decision["selected_design"]
                selected_type = "repeat" if tuple(design) in seen else "new"
                selected_index = decision["selected_pool_index"]
                candidates = decision["candidate_pool"]
                eligible_actions = {(row["action_index"], row["type"])
                                    for row in decision["actions"]}
                acquisition = decision["acquisition"]
                if acquisition["fallback_triggered"]:
                    selection_consistent = (
                        acquisition["acquisition"] == "all_zero_paired_scalarization"
                        and acquisition["fallback_design"] == design
                        and acquisition["all_zero_paired_evidence"][
                            "all_paired_gains_exactly_zero"])
                else:
                    selection_consistent = (
                        acquisition["acquisition"] == "knowledge_gradient"
                        and (selected_index, selected_type) in eligible_actions)
                if (decision["arm"] != arm or decision["calls_before"] != start - 1
                        or decision["selected_type"] != selected_type
                        or decision["policy"] != "G0"
                        or decision["settings"] != protocol["settings"]
                        or not 0 <= selected_index < len(candidates)
                        or candidates[selected_index] != design
                        or not selection_consistent
                        or decision["response_stream"] != RESPONSE_STREAM
                        or decision["action_stream"] != ACTION_STREAM
                        or decision["physical_code"] != ARM_CODES[arm]
                        or decision["arm_seed"] != seed*10+ACTION_ARM_SEED_CODE):
                    raise ValueError(f"{block}/{arm}: decision {start} differs")
                query_shadow = _read(folder / f"shadow_{start}.json")
                _shadow(query_shadow, phase="query", arm=arm, n_train=start-1,
                        expected_designs=[design], seen=seen,
                        label=f"{block}/{arm}/shadow_{start}")
                responses = []
                for call in range(start, start + (1 if arm == "sequential" else 8)):
                    row = _read(folder / f"response_{call}.json")
                    if (row["call"] != call or row["design"] != design
                            or row["response_stream"] != RESPONSE_STREAM
                            or row["physical_code"] != ARM_CODES[arm]
                            or not _finite_response(row)):
                        raise ValueError(f"{block}/{arm}: response {call} differs")
                    physical_id = (problem, seed, ARM_CODES[arm], call)
                    if physical_id in physical_ids:
                        raise ValueError(f"{block}/{arm}: duplicate physical call")
                    physical_ids.add(physical_id)
                    responses.append(row)
                actions.append({"decision": decision, "shadow": query_shadow,
                                "responses": responses})
                seen.add(tuple(design))
            endpoint = _checkpoint(folder / "shadow_terminal_160.json", arm=arm,
                                   n_train=160, axis=axis, panel=panel, seen=seen)
            arms[arm] = {"actions": actions, "endpoint": endpoint,
                         "visited": seen}
        first = {arm: arms[arm]["actions"][0]["decision"] for arm in ARMS}
        first_record = _read(block / "first_action_match.json")
        first_shared_fields = {
            arm: {key: value for key, value in decision.items()
                  if key not in ("arm", "physical_code", "batch_start_call",
                                 "batch_end_call")}
            for arm, decision in first.items()}
        if (first["sequential"]["selected_design"] !=
                first["fixed8"]["selected_design"]
                or first["sequential"]["selected_type"] !=
                first["fixed8"]["selected_type"]
                or first_shared_fields["sequential"] !=
                first_shared_fields["fixed8"]
                or first_record != {
                    "calls_before": 128,
                    "design": first["sequential"]["selected_design"],
                    "type": first["sequential"]["selected_type"],
                    "action_stream": ACTION_STREAM,
                    "arm_seed": seed*10+ACTION_ARM_SEED_CODE,
                    "both_pre_response_shadows_saved": True}):
            raise ValueError(f"{block}: first action differs between arms")
        blocks.append({"problem": problem, "geometry_seed": seed,
                       "protocol": protocol, "initial": shared,
                       "initial_shadow": shared_shadow, "panel": panel,
                       "axis": axis, "arms": arms})
    if len(physical_ids) != 1152:
        raise ValueError("saved physical-call count differs from 1152")
    return blocks


def _risk_score(points, benchmark):
    """Score one fixed design slice; empty visited/unvisited slices stay empty."""
    if not points:
        return {"designs": 0, "true_feasible": 0, "models": {}}
    designs = [tuple(point["design"]) for point in points]
    true_p = np.asarray([benchmark.violation_probability(design)
                         for design in designs])
    true_q95 = np.asarray([benchmark.mean_response(design)[2]
                           + Z95 * benchmark.noise_scale(design)
                           for design in designs])
    feasible, severe = true_p <= ALPHA, true_p > SEVERE
    models = {}
    for name in ("G0", "G1"):
        pred_p = np.asarray([point[name]["p_hat"] for point in points])
        pred_q = np.asarray([point[name]["Q"] for point in points])
        pred_q95 = np.asarray([point[name]["mean_q95"] for point in points])

        def classification(accepted):
            return {"accepted": int(accepted.sum()),
                    "true_feasible_covered": int((accepted & feasible).sum()),
                    "false_accepted": int((accepted & ~feasible).sum()),
                    "severe_false_accepted": int((accepted & severe).sum())}

        models[name] = {
            "physical_probability_mae": float(np.mean(np.abs(pred_p - true_p))),
            "conditional_q95_mae": float(np.mean(np.abs(pred_q95 - true_q95))),
            "conditional_q95_bias": float(np.mean(pred_q95 - true_q95)),
            "p_hat_at_most_005": classification(pred_p <= ALPHA),
            "posterior_Q_at_least_095": classification(pred_q >= .95),
        }
    return {"designs": len(points), "true_feasible": int(feasible.sum()),
            "true_severely_unsafe": int(severe.sum()), "models": models}


def _hv(designs, benchmark, reference):
    points = [benchmark.mean_response(design)[:2] for design in designs
              if benchmark.violation_probability(design) <= ALPHA]
    return float(hypervolume_2d(points, reference))


def _arm_score(saved, initial, front_hv, reference, benchmark, panel, axis):
    initial_seen = {tuple(row["design"]) for row in initial}
    seen = set(initial_seen)
    actions = []
    for action in saved["actions"]:
        decision = action["decision"]
        design = tuple(decision["selected_design"])
        true_p = benchmark.violation_probability(design)
        shadow = action["shadow"]["points"][0]
        n_physical = len(action["responses"])
        actions.append({
            "first_call": action["responses"][0]["call"],
            "design": list(design), "selected_type": decision["selected_type"],
            "physical_responses": n_physical,
            "true_p": true_p,
            "observed_violations": sum(row["response"][2] > 0.
                                       for row in action["responses"]),
            "G0_p_hat": shadow["G0"]["p_hat"],
            "G1_p_hat": shadow["G1"]["p_hat"],
        })
        seen.add(design)
    assert seen == saved["visited"]
    initial_hv = _hv(initial_seen, benchmark, reference)
    final_hv = _hv(seen, benchmark, reference)
    endpoint = saved["endpoint"]["points"]
    axis_len = len(axis)
    axis_points, panel_points = endpoint[:axis_len], endpoint[axis_len:]
    if len(panel_points) != len(panel):
        raise ValueError("saved endpoint panel size differs")
    query_points = [action["shadow"]["points"][0]
                    for action in saved["actions"]]
    compute = [action["decision"].get("seconds", {}) for action in saved["actions"]]
    compute_seconds = {part: float(sum(row.get(part, 0.) for row in compute))
                       for part in ("fit", "candidate", "selection", "evaluation")}
    compute_seconds["total"] = sum(compute_seconds.values())
    support = [action["decision"]["terminal_support"]["indices"]
               for action in saved["actions"]
               if "terminal_support" in action["decision"]]
    objective_reference_support = [
        action["decision"]["objective_reference_path_support"]
        for action in saved["actions"]
        if "objective_reference_path_support" in action["decision"]]
    return {
        "initial_visited_true_feasible_hv_ratio": initial_hv / front_hv,
        "final_visited_true_feasible_hv_ratio": final_hv / front_hv,
        "visited_hv_gain_ratio": (final_hv - initial_hv) / front_hv,
        "unique_visited": len(seen),
        "unique_true_feasible_visited": sum(
            benchmark.violation_probability(design) <= ALPHA for design in seen),
        "new_decisions": sum(row["selected_type"] == "new" for row in actions),
        "repeat_decisions": sum(row["selected_type"] == "repeat" for row in actions),
        "all_zero_kg_fallback_decisions": sum(
            action["decision"]["acquisition"]["fallback_triggered"]
            for action in saved["actions"]),
        "new_physical_calls": sum(row["selected_type"] == "new" for row in actions),
        "repeat_physical_calls": sum(
            row["physical_responses"] - (row["selected_type"] == "new")
            for row in actions),
        "physical_responses": sum(row["physical_responses"] for row in actions),
        "physical_queries_true_p_above_005": sum(
            row["physical_responses"] for row in actions if row["true_p"] > ALPHA),
        "physical_queries_true_p_above_010": sum(
            row["physical_responses"] for row in actions if row["true_p"] > SEVERE),
        "observed_violations": sum(row["observed_violations"] for row in actions),
        "decision_states_with_support_record": len(support),
        "zero_terminal_support_decisions": sum(not row for row in support),
        "decision_states_with_reference_support_record":
            len(objective_reference_support),
        "zero_objective_reference_path_support_decisions": sum(
            row["paths_with_any_candidate"] == 0
            for row in objective_reference_support),
        "recorded_compute_seconds": compute_seconds,
        "selected_query_risk": _risk_score(query_points, benchmark),
        "endpoint_axis_unvisited_risk": _risk_score(
            [point for point in axis_points if not point["visited"]], benchmark),
        "endpoint_axis_visited_risk": _risk_score(
            [point for point in axis_points if point["visited"]], benchmark),
        "endpoint_panel_unvisited_risk": _risk_score(
            [point for point in panel_points if not point["visited"]], benchmark),
        "endpoint_panel_visited_risk": _risk_score(
            [point for point in panel_points if point["visited"]], benchmark),
        "actions": actions,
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
            raise ValueError(f"{block['problem']}: analytic front has zero HV")
        initial_points = block["initial_shadow"]["points"]
        axis_len = len(block["axis"])
        initial = {
            "axis_unvisited": _risk_score(
                [point for point in initial_points[:axis_len]
                 if not point["visited"]], benchmark),
            "axis_visited": _risk_score(
                [point for point in initial_points[:axis_len]
                 if point["visited"]], benchmark),
            "panel_unvisited": _risk_score(
                [point for point in initial_points[axis_len:]
                 if not point["visited"]], benchmark),
        }
        arms = {arm: _arm_score(block["arms"][arm], block["initial"],
                                front_hv, reference, benchmark,
                                block["panel"], block["axis"])
                for arm in ARMS}
        results.append({
            "problem": block["problem"],
            "geometry_seed": block["geometry_seed"],
            "analytic_true_feasible_front_hv": front_hv,
            "initial_checkpoint_risk": initial,
            "arms": arms,
            "sequential_minus_fixed8_final_hv_ratio":
                arms["sequential"]["final_visited_true_feasible_hv_ratio"]
                - arms["fixed8"]["final_visited_true_feasible_hv_ratio"],
        })
    return {"physical_calls": 1152, "shared_initial_calls": 6*128,
            "extension_calls_by_arm": {arm: 6*32 for arm in ARMS},
            "effective_calls_per_arm_per_block": 160,
            "independent_terminal_validation_calls": 0,
            "blocks": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--json-output", type=Path)
    args = parser.parse_args()
    result = analyze(args.output_root)
    if args.json_output:
        with args.json_output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    print(json.dumps({"blocks": len(result["blocks"]),
                      "physical_calls": result["physical_calls"],
                      "sequential_minus_fixed8_final_hv_ratio": [
                          row["sequential_minus_fixed8_final_hv_ratio"]
                          for row in result["blocks"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
