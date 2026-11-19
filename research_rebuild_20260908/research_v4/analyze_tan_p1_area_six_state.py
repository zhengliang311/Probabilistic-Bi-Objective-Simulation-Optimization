"""Read-only analysis of the fixed six-state P1/B objective-area study.

``screen`` reads all six saved 128-response prefixes and call-129 baseline
decisions. It never queries Tan analytic truth. ``continuations`` first checks
that every triggered pair has 32 complete saved responses per policy, then
uses the existing visited-set scorer. Neither command simulates a response.
"""

import argparse
import json
from itertools import product
from math import isfinite
from pathlib import Path

from .analyze_tan_p1_area_pilot import _score_policy, _truth_cache
from .run_tan_adaptive_initialization import initial_designs_from_source
from .run_tan_tail_shape_fixed_sequences import MANIFEST
from .tan_stress_benchmarks import TanStressBenchmark
from .terminal import hypervolume_2d


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOT = ROOT / "outputs/tan_p1_area_six_state_20261003"
PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026092713, 2026092714)
RESPONSE_STREAM = 20261003
INITIAL_CALLS = 128
LAST_CALL = 160
POLICIES = ("P1_B", "P1_B_AREA")
POLICY_CODES = {"P1_B": 1, "P1_B_AREA": 2}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _finite_vector(values):
    return len(values) == 3 and all(isfinite(float(v)) for v in values)


def _prefix_and_decision(arm, problem, seed):
    """Validate complete physical prefix and saved pre-response decision."""
    shared = arm / "shared"
    protocol = _read(shared / "protocol.json")
    summary = _read(shared / "summary.json")
    schedule = _read(shared / "initial_designs.json")["designs"]
    rows = [json.loads(line) for line in
            (shared / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
    source, source_designs = initial_designs_from_source(MANIFEST, problem, seed)
    if (protocol["problem"] != problem or protocol["arm_seed"] != seed
            or protocol["response_stream"] != RESPONSE_STREAM
            or protocol["regime"] != "heteroscedastic_gaussian"
            or Path(protocol["source"]) != source.resolve()
            or protocol["initial_calls"] != INITIAL_CALLS
            or protocol["last_learning_call"] != LAST_CALL
            or summary["attempted"] != INITIAL_CALLS
            or summary["completed"] != INITIAL_CALLS
            or len(schedule) != INITIAL_CALLS or len(rows) != INITIAL_CALLS
            or schedule != [list(point) for point in source_designs]
            or (shared / "pending.json").exists()):
        raise ValueError(f"{arm}: shared 128-response prefix is incomplete or different")
    for call, (design, row) in enumerate(zip(schedule, rows), 1):
        if (row["call"] != call or row["design"] != design
                or not _finite_vector(row["response"])):
            raise ValueError(f"{arm}: shared call {call} differs from schedule")

    decision = _read(arm / "P1_B/decision_129.json")
    scores = decision["independent_action_scores"]
    pool = decision["candidate_pool"]
    path_support = decision["objective_reference_path_support"]
    seconds = decision["seconds"]
    all_zero = len(scores) == 16 and all(
        row["paired_gain"] == 0. for row in scores)
    supported_paths = path_support["paths_with_any_candidate"]
    if (decision["policy"] != "P1_B"
            or decision["response_stream"] != RESPONSE_STREAM
            or decision.get("action_stream", RESPONSE_STREAM) != RESPONSE_STREAM
            or decision["arm_seed"] != seed or decision["calls_before"] != INITIAL_CALLS
            or decision["learning_step"] != 1
            or decision["candidate_diagnostics"]["candidate_rule"] != "P1"
            or decision["candidate_diagnostics"]["coordinate_scans"] != 360
            or len(scores) != 16
            or decision["settings"]["selection_paths"] != 128
            or decision["settings"]["fantasies"] != 8
            or decision["settings"]["evaluation_paths"] != 2048
            or not pool or not 0 <= decision["selected_pool_index"] < len(pool)
            or pool[decision["selected_pool_index"]] != decision["selected_design"]
            or not isinstance(supported_paths, int)
            or not 0 <= supported_paths <= 128
            or path_support["paths_total"] != 128
            or any(not isfinite(float(seconds[key])) or seconds[key] < 0.
                   for key in ("fit", "candidate", "selection", "evaluation"))
            or (arm / "P1_B/response_129.json").exists() and
            not (arm / "P1_B_AREA/decision_129.json").exists()):
        raise ValueError(f"{arm}: call-129 decision is missing or inconsistent")
    trigger = all_zero and supported_paths > 0
    area_path = arm / "P1_B_AREA/decision_129.json"
    if trigger:
        area = _read(area_path)
        if (area["policy"] != "P1_B_AREA"
                or area["response_stream"] != RESPONSE_STREAM
                or area["calls_before"] != INITIAL_CALLS
                or area["candidate_pool"] != pool
                or area["independent_action_scores"] != scores
                or area["objective_reference_path_support"] != path_support
                or area["acquisition"]["acquisition"] !=
                "all_zero_paired_objective_area"):
            raise ValueError(f"{arm}: triggered AREA first decision differs")
    elif (area_path.exists() or list((arm / "P1_B").glob("response_*.json"))
          or list((arm / "P1_B_AREA").glob("response_*.json"))):
        raise ValueError(f"{arm}: non-triggered state has a continuation")
    return protocol, rows, decision, {
        "problem": problem, "arm_seed": seed,
        "shared_physical_calls": INITIAL_CALLS,
        "ordinary_action_count": len(scores),
        "ordinary_paired_gains_all_zero": all_zero,
        "objective_paths_with_candidate_in_reference": supported_paths,
        "objective_paths_total": path_support["paths_total"],
        "trigger": trigger,
        "candidate_pool_size": len(pool),
        "coordinate_added_count": decision["candidate_diagnostics"].get("coordinate_added"),
        "selected_baseline_design": decision["selected_design"],
        "first_decision_seconds": {key: float(seconds[key]) for key in
                                   ("fit", "candidate", "selection", "evaluation")},
        "first_decision_seconds_total": sum(float(seconds[key]) for key in
                                             ("fit", "candidate", "selection", "evaluation")),
    }


def _screen_all(output_root):
    states = []
    for problem, seed in product(PROBLEMS, SEEDS):
        arm = output_root / f"{problem}_{seed}"
        protocol, initial, decision, row = _prefix_and_decision(arm, problem, seed)
        saved_screen = _read(arm / "screening.json")
        reference = _read(Path(protocol["source"]) / "protocol.json")["reference"]
        if (saved_screen["problem"] != problem or saved_screen["arm_seed"] != seed
                or saved_screen["response_stream"] != RESPONSE_STREAM
                or saved_screen["reference"] != reference
                or saved_screen["triggered"] != row["trigger"]
                or saved_screen["all_paired_gains_exactly_zero"] !=
                row["ordinary_paired_gains_all_zero"]
                or saved_screen["candidate_pool_size"] != row["candidate_pool_size"]
                or saved_screen["objective_reference_path_support"] !=
                decision["objective_reference_path_support"]
                or saved_screen["P1_B_selected_design"] !=
                row["selected_baseline_design"]):
            raise ValueError(f"{arm}: saved screening differs from call-129 decision")
        if row["trigger"] and saved_screen["P1_B_AREA_selected_design"] != _read(
                arm / "P1_B_AREA/decision_129.json")["selected_design"]:
            raise ValueError(f"{arm}: saved AREA screening decision differs")
        states.append((arm, protocol, initial, decision, row))
    saved_summary = _read(output_root / "screening_summary.json")
    triggered_ids = [f"{row['problem']}_{row['arm_seed']}" for *_, row in states
                     if row["trigger"]]
    if (saved_summary["screened_blocks"] != len(states)
            or saved_summary["triggered_blocks"] != len(triggered_ids)
            or saved_summary["triggered_arm_ids"] != triggered_ids
            or saved_summary["shared_physical_calls"] != INITIAL_CALLS * len(states)
            or saved_summary["response_stream"] != RESPONSE_STREAM):
        raise ValueError("saved six-state screening summary differs from decisions")
    return states


def screen(output_root=OUTPUT_ROOT):
    """Return six pre-response screening records; no analytic truth calls."""
    states = _screen_all(Path(output_root))
    rows = [state[4] for state in states]
    return {
        "response_stream": RESPONSE_STREAM,
        "states": rows,
        "screened_states": len(rows),
        "triggered_states": sum(row["trigger"] for row in rows),
        "shared_physical_calls": len(rows) * INITIAL_CALLS,
        "first_decision_seconds_total": sum(
            row["first_decision_seconds_total"] for row in rows),
        "analytic_truth_queries": 0,
    }


def _complete_actions(arm, protocol, initial, first_decision):
    """Validate both complete adaptive histories before returning either one."""
    saved = {}
    seen_initial = {tuple(row["design"]) for row in initial}
    for policy in POLICIES:
        folder = arm / policy
        if list(folder.glob("pending_*.json")) or list(folder.glob("failure_*.json")):
            raise ValueError(f"{arm}/{policy}: unresolved physical attempt")
        seen = set(seen_initial)
        actions = []
        for call in range(INITIAL_CALLS + 1, LAST_CALL + 1):
            decision = _read(folder / f"decision_{call}.json")
            response = _read(folder / f"response_{call}.json")
            design = decision["selected_design"]
            index = decision["selected_pool_index"]
            if (decision["policy"] != policy
                    or decision["response_stream"] != RESPONSE_STREAM
                    or decision.get("action_stream", RESPONSE_STREAM) != RESPONSE_STREAM
                    or decision["calls_before"] != call - 1
                    or decision["learning_step"] != call - INITIAL_CALLS
                    or decision["settings"] != protocol["settings"]
                    or not 0 <= index < len(decision["candidate_pool"])
                    or decision["candidate_pool"][index] != design
                    or decision["selected_type"] !=
                    ("repeat" if tuple(design) in seen else "new")
                    or response["policy"] != policy or response["call"] != call
                    or response["response_stream"] != RESPONSE_STREAM
                    or response["policy_code"] != POLICY_CODES[policy]
                    or response["design"] != design
                    or not _finite_vector(response["response"])):
                raise ValueError(f"{arm}/{policy}: call {call} is inconsistent")
            if call == INITIAL_CALLS + 1 and policy == "P1_B" and decision != first_decision:
                raise ValueError(f"{arm}: screened baseline decision changed")
            support = decision["objective_reference_path_support"]
            supported = support["paths_with_any_candidate"]
            if (support["paths_total"] != 128 or not isinstance(supported, int)
                    or not 0 <= supported <= 128):
                raise ValueError(f"{arm}/{policy}: call {call} path support differs")
            decision["_replayed_objective_path_support"] = supported > 0
            seen.add(tuple(design))
            actions.append((decision, response))
        saved[policy] = actions
    return saved


def continuations(output_root=OUTPUT_ROOT):
    """Score only triggered, fully completed pairs after six-state screening."""
    states = _screen_all(Path(output_root))
    triggered = [state for state in states if state[4]["trigger"]]
    complete = {}
    for arm, protocol, initial, decision, row in triggered:
        complete[(row["problem"], row["arm_seed"])] = _complete_actions(
            arm, protocol, initial, decision)
    # No analytic truth is constructed above this line. Incomplete runs stop here.
    results = []
    for arm, protocol, initial, _, row in triggered:
        problem, seed = row["problem"], row["arm_seed"]
        actions = complete[(problem, seed)]
        benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
        truth = _truth_cache(benchmark)
        reference = _read(Path(protocol["source"]) / "protocol.json")["reference"]
        front = set(benchmark.reference_designs())
        front_hv = hypervolume_2d([truth(point)[1] for point in front], reference)
        scored = {policy: _score_policy(initial, actions[policy], truth, front,
                                       reference, benchmark.spec.max_violation_probability)
                  for policy in POLICIES}
        for result in scored.values():
            result["initial_visited_true_feasible_hv_ratio"] = (
                result["initial_visited_true_feasible_hv"] / front_hv)
            result["final_visited_true_feasible_hv_ratio"] = (
                result["final_visited_true_feasible_hv"] / front_hv)
            for point in result["hv_trajectory"]:
                point["front_hv_ratio"] = point["visited_true_feasible_hv"] / front_hv
        results.append({
            "problem": problem, "arm_seed": seed,
            "analytic_true_feasible_front_hv": front_hv,
            "first_actions": {policy: actions[policy][0][0]["selected_design"]
                              for policy in POLICIES},
            "P1_B_AREA_minus_P1_B_final_hv_ratio":
                scored["P1_B_AREA"]["final_visited_true_feasible_hv_ratio"] -
                scored["P1_B"]["final_visited_true_feasible_hv_ratio"],
            "policies": scored,
        })
    return {
        "screen": screen(output_root),
        "completed_triggered_states": len(results),
        "new_learning_physical_calls": 64 * len(results),
        "total_new_physical_calls": 6 * INITIAL_CALLS + 64 * len(results),
        "independent_terminal_validation_calls": 0,
        "conditional_results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("screen", "continuations"))
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = screen(args.output_root) if args.command == "screen" else continuations(args.output_root)
    output = args.output or args.output_root / f"{args.command}_analysis.json"
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"command": args.command,
                      "screened_states": result.get("screened_states", 6),
                      "triggered_states": result.get("triggered_states",
                                                     result["screen"]["triggered_states"]
                                                     if "screen" in result else None)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
