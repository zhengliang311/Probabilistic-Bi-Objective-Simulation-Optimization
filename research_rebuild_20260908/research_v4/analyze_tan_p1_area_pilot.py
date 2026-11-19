"""Score the completed RZDT2 paired P1/B area pilot after both call-160 responses.

The complete saved-decision/response preflight precedes every analytic truth
query. No simulator is called. Objective-path replay is limited to all-zero
AREA steps for which the area rule did not activate.
"""

import argparse
import json
from math import isfinite
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from .adaptive_b_g0_step import (_draw_paths, _history, _prefix_stats,
                                 action_rngs)
from .fixed_search import _arrays
from .objective_models import fit_objective, update_objective
from .run_tan_p1_area_pilot import (INITIAL_CALLS, LAST_CALL, OUTPUT_ROOT,
                                    POLICIES, POLICY_CODES, RESPONSE_STREAM)
from .terminal import hypervolume_2d


PROBLEM = "RZDT2"
ARM_SEED = 2026092714
ARM = OUTPUT_ROOT / f"{PROBLEM}_{ARM_SEED}"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _preflight(arm, *, expected_response_stream=RESPONSE_STREAM,
               expected_action_stream=None, expected_shared_source=None):
    """Return only saved data, or fail before constructing an evaluator."""
    if expected_action_stream is None:
        expected_action_stream = expected_response_stream
    shared = arm / "shared"
    protocol = _read(shared / "protocol.json")
    summary = _read(shared / "summary.json")
    schedule = _read(shared / "initial_designs.json")["designs"]
    responses = [json.loads(line) for line in
                 (shared / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
    if (protocol["problem"] != PROBLEM or protocol["arm_seed"] != ARM_SEED
            or protocol["response_stream"] != expected_response_stream
            or protocol.get("action_stream", expected_response_stream)
            != expected_action_stream
            or protocol["policies"] != list(POLICIES)
            or protocol["last_learning_call"] != LAST_CALL
            or summary["attempted"] != INITIAL_CALLS
            or summary["completed"] != INITIAL_CALLS
            or len(schedule) != INITIAL_CALLS or len(responses) != INITIAL_CALLS
            or (shared / "pending.json").exists()):
        raise ValueError("shared initial block is incomplete or differs from pilot")
    if expected_shared_source is not None:
        source = Path(expected_shared_source) / "shared"
        if (Path(protocol["shared_source"]) != Path(expected_shared_source).resolve()
                or protocol["shared_response_stream"] != expected_action_stream
                or summary["shared_response_stream"] != expected_action_stream
                or summary["new_physical_calls"] != 0
                or schedule != _read(source / "initial_designs.json")["designs"]
                or responses != [json.loads(line) for line in
                                 (source / "responses.jsonl").read_text(
                                     encoding="utf-8").splitlines()]):
            raise ValueError("conditional shared prefix differs from saved source")
    for call, (design, row) in enumerate(zip(schedule, responses), 1):
        if (row["call"] != call or row["design"] != design
                or len(row["response"]) != 3
                or not all(isfinite(float(y)) for y in row["response"])):
            raise ValueError(f"shared call {call} differs from its decision")

    saved = {}
    for policy in POLICIES:
        folder = arm / policy
        if list(folder.glob("pending_*.json")) or list(folder.glob("failure_*.json")):
            raise ValueError(f"{policy}: unresolved physical attempt")
        seen = {tuple(design) for design in schedule}
        actions = []
        for call in range(INITIAL_CALLS + 1, LAST_CALL + 1):
            decision = _read(folder / f"decision_{call}.json")
            response = _read(folder / f"response_{call}.json")
            design = decision["selected_design"]
            index = decision["selected_pool_index"]
            if (decision["policy"] != policy
                    or decision["response_stream"] != expected_response_stream
                    or decision.get("action_stream", expected_response_stream)
                    != expected_action_stream
                    or decision["calls_before"] != call - 1
                    or decision["learning_step"] != call - INITIAL_CALLS
                    or decision["settings"] != protocol["settings"]
                    or decision["candidate_pool"][index] != design
                    or decision["selected_type"] !=
                    ("repeat" if tuple(design) in seen else "new")
                    or response["policy"] != policy or response["call"] != call
                    or response["response_stream"] != expected_response_stream
                    or response["policy_code"] != POLICY_CODES[policy]
                    or response["design"] != design
                    or len(response["response"]) != 3
                    or not all(isfinite(float(y)) for y in response["response"])):
                raise ValueError(f"{policy} call {call} differs from saved decision")
            seen.add(tuple(design))
            actions.append((decision, response))
        saved[policy] = actions
    return protocol, responses, saved


def _objective_path_replay(initial, preceding, decision, domain, reference,
                           action_stream):
    """Recreate only the stored-prefix objective draw criterion, without truth."""
    rows = [*initial, *preceding]
    stats, observations = _history(rows, domain)
    calls = len(rows)
    _, x, counts, means, sse, _ = _arrays(stats, domain)
    anchor_call = 128 + 128 * ((calls - 128) // 128)
    if calls == anchor_call:
        models = tuple(fit_objective(x, counts, means[:, j], sse[:, j],
                                     residual=True, ard=False) for j in range(2))
    else:
        anchor = _prefix_stats(observations, anchor_call)
        _, ax, an, am, ass, _ = _arrays(anchor, domain)
        models = tuple(update_objective(
            fit_objective(ax, an, am[:, j], ass[:, j], residual=True, ard=False),
            x, counts, means[:, j], sse[:, j], refit=False) for j in range(2))
    x_pool = np.asarray([domain.normalize(point)
                         for point in decision["candidate_pool"]])
    predictions = [model.predict(x_pool) for model in models]
    rng = action_rngs(action_stream, 2, ARM_SEED, "B",
                      calls - INITIAL_CALLS + 1)["selection"]
    n_paths = decision["settings"]["selection_paths"]
    paths = np.stack([_draw_paths(row["mean"], row["covariance"], rng, n_paths)
                      for row in predictions], axis=2)
    count = int(np.any(np.all(paths < reference, axis=2), axis=1).sum())
    widths = []
    for row, limit in zip(predictions, reference):
        mean = np.asarray(row["mean"])
        sd = np.sqrt(np.maximum(np.diag(row["covariance"]), 0.))
        width = np.maximum(limit - mean, 0.)
        positive = sd > 0.
        z = (limit - mean[positive]) / sd[positive]
        width[positive] = ((limit - mean[positive]) * ndtr(z)
                           + sd[positive] * np.exp(-.5 * z*z) / np.sqrt(2*np.pi))
        widths.append(width)
    return {"paths_with_any_objective_point_in_reference": count,
            "max_expected_single_point_objective_area": float(np.max(widths[0]*widths[1]))}


def _truth_cache(benchmark):
    cache = {}

    def evaluate(design):
        key = tuple(design)
        if key not in cache:
            cache[key] = (float(benchmark.violation_probability(key)),
                          tuple(map(float, benchmark.mean_response(key)[:2])))
        return cache[key]

    return evaluate


def _score_policy(initial, actions, truth, front, reference, alpha):
    seen = {tuple(row["design"]) for row in initial}

    def stats_for_designs(designs):
        feasible = [design for design in designs if truth(design)[0] <= alpha]
        relevant = [design for design in feasible
                    if all(a < b for a, b in zip(truth(design)[1], reference))]
        hv = hypervolume_2d([truth(design)[1] for design in relevant], reference)
        return float(hv), len(feasible), len(relevant), len(set(relevant) & front)

    initial_hv, initial_safe, initial_relevant, initial_front = stats_for_designs(seen)
    trajectory = [{"call": INITIAL_CALLS, "visited_true_feasible_hv": initial_hv,
                   "unique_true_feasible": initial_safe,
                   "unique_true_feasible_in_reference": initial_relevant,
                   "visited_reference_front_designs": initial_front}]
    records = []
    time = {key: 0. for key in ("fit", "candidate", "selection", "evaluation")}
    for call, (decision, response) in enumerate(actions, INITIAL_CALLS + 1):
        design = tuple(decision["selected_design"])
        selected_p, objectives = truth(design)
        pool = [tuple(point) for point in decision["candidate_pool"]]
        pool_relevant = sum(truth(point)[0] <= alpha and
                            all(a < b for a, b in zip(truth(point)[1], reference))
                            for point in pool)
        paired = decision["independent_action_scores"]
        all_zero = bool(paired) and all(row["paired_gain"] == 0. for row in paired)
        acquisition = decision["acquisition"]
        area_used = acquisition["acquisition"] == "all_zero_paired_objective_area"
        if area_used and not all_zero:
            raise ValueError(f"call {call}: area fallback without all-zero paired gains")
        # Positive expected retained HV implies at least one objective path
        # enters the reference region, even without a stored path count.
        positive_joint_utility = decision["selection_baseline_utility"] > 0.
        support = (True if area_used or positive_joint_utility else
                   decision.get("_replayed_objective_path_support"))
        for key in time:
            time[key] += float(decision["seconds"][key])
        seen.add(design)
        hv, safe_count, relevant_count, front_count = stats_for_designs(seen)
        trajectory.append({"call": call, "visited_true_feasible_hv": hv,
                           "unique_true_feasible": safe_count,
                           "unique_true_feasible_in_reference": relevant_count,
                           "visited_reference_front_designs": front_count})
        records.append({
            "call": call, "design": list(design), "type": decision["selected_type"],
            "predicted_p": decision["selected_predictive_violation_probability"],
            "true_p": selected_p, "true_objectives": objectives,
            "true_feasible_in_reference": selected_p <= alpha and all(
                a < b for a, b in zip(objectives, reference)),
            "candidate_true_feasible_in_reference_count": pool_relevant,
            "candidate_pool_size": len(pool),
            "ordinary_paired_gains_all_zero": all_zero,
            "positive_joint_terminal_utility": positive_joint_utility,
            "objective_path_support": support,
            "objective_path_replay": decision.get("_replayed_objective_path_details"),
            "acquisition": acquisition["acquisition"],
            "fallback_triggered": bool(acquisition["fallback_triggered"]),
            "observed_violation": response["response"][2] > 0.,
            "visited_true_feasible_hv_after": hv,
        })
    final_hv = trajectory[-1]["visited_true_feasible_hv"]
    return {
        "initial_visited_true_feasible_hv": initial_hv,
        "final_visited_true_feasible_hv": final_hv,
        "visited_true_feasible_hv_gain": final_hv - initial_hv,
        "new": sum(row["type"] == "new" for row in records),
        "repeat": sum(row["type"] == "repeat" for row in records),
        "learning_queries_true_p_above_005": sum(row["true_p"] > .05 for row in records),
        "learning_queries_true_p_above_010": sum(row["true_p"] > .10 for row in records),
        "learning_queries_predicted_safe_true_unsafe": sum(
            row["predicted_p"] <= .05 < row["true_p"] for row in records),
        "learning_queries_predicted_safe_true_severely_unsafe": sum(
            row["predicted_p"] <= .05 and row["true_p"] > .10 for row in records),
        "ordinary_all_zero_steps": sum(row["ordinary_paired_gains_all_zero"] for row in records),
        "positive_joint_terminal_utility_steps": sum(
            row["positive_joint_terminal_utility"] for row in records),
        "objective_path_support_steps": sum(
            row["objective_path_support"] is True for row in records),
        "zero_terminal_support_steps": sum(
            not decision["terminal_support"]["indices"] for decision, _ in actions),
        "fallback_steps": sum(row["fallback_triggered"] for row in records),
        "area_fallback_steps": sum(row["acquisition"] ==
                                   "all_zero_paired_objective_area" for row in records),
        "selected_true_feasible_in_reference_steps": sum(
            row["true_feasible_in_reference"] for row in records),
        "steps_with_true_feasible_reference_candidate": sum(
            row["candidate_true_feasible_in_reference_count"] > 0 for row in records),
        "recorded_decision_compute_seconds": time,
        "recorded_decision_compute_seconds_total": sum(time.values()),
        "hv_trajectory": trajectory,
        "actions": records,
    }


def analyze(arm=ARM, *, expected_response_stream=RESPONSE_STREAM,
            expected_action_stream=None, expected_shared_source=None,
            first_step_check=None):
    arm = Path(arm)
    protocol, initial, saved = _preflight(
        arm, expected_response_stream=expected_response_stream,
        expected_action_stream=expected_action_stream,
        expected_shared_source=expected_shared_source)
    if first_step_check is not None:
        first_step_check({policy: saved[policy][0][0] for policy in POLICIES})
    reference = _read(Path(protocol["source"]) / "protocol.json")["reference"]

    # Fill only missing AREA-trigger diagnostics from already observed prefixes.
    from .tan_stress_benchmarks import TanStressBenchmark
    domain = TanStressBenchmark(PROBLEM, "heteroscedastic_gaussian").domain
    preceding = []
    for decision, response in saved["P1_B_AREA"]:
        all_zero = (bool(decision["independent_action_scores"]) and all(
            row["paired_gain"] == 0. for row in decision["independent_action_scores"]))
        if all_zero and decision["acquisition"]["acquisition"] != "all_zero_paired_objective_area":
            detail = _objective_path_replay(
                initial, preceding, decision, domain, np.asarray(reference),
                protocol.get("action_stream", expected_response_stream))
            if (detail["paths_with_any_objective_point_in_reference"] > 0
                    and detail["max_expected_single_point_objective_area"] > 0.):
                raise ValueError("saved AREA action contradicts its reconstructed trigger")
            decision["_replayed_objective_path_details"] = detail
            decision["_replayed_objective_path_support"] = bool(
                detail["paths_with_any_objective_point_in_reference"])
        preceding.append({"call": response["call"],
                          "design": response["design"],
                          "response": response["response"]})

    # Analytic evaluator calls begin only after every call-160 record passed preflight.
    benchmark = TanStressBenchmark(PROBLEM, "heteroscedastic_gaussian")
    truth = _truth_cache(benchmark)
    front = set(benchmark.reference_designs())
    alpha = benchmark.spec.max_violation_probability
    front_hv = hypervolume_2d([truth(point)[1] for point in front], reference)
    policies = {policy: _score_policy(initial, saved[policy], truth, front,
                                       reference, alpha) for policy in POLICIES}
    for result in policies.values():
        result["initial_visited_true_feasible_hv_ratio"] = (
            result["initial_visited_true_feasible_hv"] / front_hv)
        result["final_visited_true_feasible_hv_ratio"] = (
            result["final_visited_true_feasible_hv"] / front_hv)
        for row in result["hv_trajectory"]:
            row["front_hv_ratio"] = row["visited_true_feasible_hv"] / front_hv
    return {
        "problem": PROBLEM, "arm_seed": ARM_SEED,
        "response_stream": expected_response_stream,
        "shared_response_stream": protocol.get("shared_response_stream",
                                                expected_response_stream),
        "action_stream": protocol.get("action_stream", expected_response_stream),
        "reference": reference,
        "analytic_true_feasible_front_hv": float(front_hv),
        "analytic_true_feasible_front_design_count": len(front),
        "shared_physical_calls": INITIAL_CALLS,
        "learning_physical_calls_per_policy": LAST_CALL - INITIAL_CALLS,
        "total_physical_calls": INITIAL_CALLS + len(POLICIES)*(LAST_CALL - INITIAL_CALLS),
        "new_physical_calls_in_this_run": (len(POLICIES)*(LAST_CALL - INITIAL_CALLS)
                                            if expected_shared_source is not None
                                            else INITIAL_CALLS + len(POLICIES)*(LAST_CALL - INITIAL_CALLS)),
        "independent_terminal_validation_calls": 0,
        "P1_B_AREA_minus_P1_B_final_hv_ratio":
            policies["P1_B_AREA"]["final_visited_true_feasible_hv_ratio"] -
            policies["P1_B"]["final_visited_true_feasible_hv_ratio"],
        "policies": policies,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", type=Path, default=ARM)
    parser.add_argument("--output", type=Path, default=OUTPUT_ROOT / "analysis.json")
    args = parser.parse_args()
    result = analyze(args.arm)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"physical_calls": result["total_physical_calls"],
                      "area_minus_baseline_hv_ratio":
                      result["P1_B_AREA_minus_P1_B_final_hv_ratio"]}))


if __name__ == "__main__":
    main()
