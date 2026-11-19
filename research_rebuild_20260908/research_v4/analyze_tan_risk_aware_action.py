"""Analyze the fixed Tan risk-blind/risk-screened action pairs without simulation.

Both rules act every fourth learning response. Analytic Tan truth is consulted
only after the saved action histories and terminal model selections are fixed.
"""

import argparse
from collections import Counter
from dataclasses import asdict
from itertools import product
import json
from pathlib import Path

import numpy as np

from .analyze_tan_prospective_panel import (
    PROBLEMS, SAVED_CALLS, _evaluate_arm, _initial_responses, _read, _resolve,
)
from .fixed_search import write_json
from .run_tan_kg_pilot import REFERENCES
from .sequential_kg_search import SequentialKGConfig
from .tan_benchmarks import TanBenchmark


SEEDS = (2026092713, 2026092714)
RULES = {"blind": "periodic_lcb_c16",
         "feasible": "periodic_lcb_c16_feasible"}
QUALITY = {
    "observed_archive_true_safe_hv_ratio":
        lambda arm: arm["observed_archive_true_safe_hv_ratio"],
    "true_oracle_greedy_expected_validated_hv_ratio":
        lambda arm: arm["true_oracle_greedy_terminal"][
            "expected_true_safe_validated_hv_ratio"],
    "model_terminal_posthoc_expected_validated_hv_ratio":
        lambda arm: arm["model_terminal"][
            "expected_true_safe_validated_hv_ratio"],
}


def _check_arm(source, problem, seed, rule):
    protocol, summary = _read(source / "protocol.json"), _read(source / "summary.json")
    benchmark = TanBenchmark(problem)
    expected = asdict(SequentialKGConfig(
        kg_numeric_rule="explicit_active", all_zero_paired_fallback=True,
        candidate_rule="coordinate", shortlist_rule="terminal_support",
        action_allocation_rule=RULES[rule]))
    if (protocol["config"] != expected
            or protocol["seed"] != seed
            or protocol["metadata"] != {"problem": problem, "model": "isotropic"}
            or protocol["domain_levels"] != [list(axis) for axis in benchmark.domain.levels]
            or protocol["reference"] != list(REFERENCES[problem])
            or protocol["alpha"] != benchmark.spec.max_violation_probability
            or summary["status"] != "paused_learning"
            or summary["attempted"] != SAVED_CALLS
            or summary["completed"] != SAVED_CALLS
            or summary["phase_attempted"] != {"initialization": 128, "learning": 129}
            or summary["validation_calls"] != 0):
        raise ValueError(f"{source}: arm does not match the fixed risk-screen panel")
    return protocol, summary, benchmark


def _dominates(first, second):
    return all(x <= y for x, y in zip(first, second)) and any(
        x < y for x, y in zip(first, second))


def _activity(source, benchmark, rule):
    initial, learning, scores = [], {}, []
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["event"] == "responses":
                if row["phase"] == "initialization":
                    initial.append(row)
                elif row["phase"] == "learning":
                    call = row["completed"] - 1
                    if call in learning:
                        raise ValueError(f"{source}: repeated learning response {call}")
                    learning[call] = row
            elif row["event"] == "action_scores":
                scores.append(row)
    calls = list(range(128, SAVED_CALLS))
    if (len(initial) != 128 or sorted(learning) != calls
            or [row["calls"] for row in scores] != calls):
        raise ValueError(f"{source}: incomplete action/response sequence")

    alpha = benchmark.spec.max_violation_probability
    seen = {tuple(row["design"]) for row in initial}
    safe_seen = {point for point in seen
                 if benchmark.violation_probability(point) <= alpha}
    scheduled, changed, outside_shortlist = [], 0, 0
    observed_violations = true_infeasible = 0
    forced_observed_violations = forced_true_infeasible = 0
    forced_dominated = fallback = 0
    eligible_counts, original_types, selected_types = [], Counter(), Counter()
    primary_objectives = Counter()
    for score in scores:
        call = score["calls"]
        point = tuple(score["selected_design"])
        response = learning[call]
        expected_type = "repeat" if point in seen else "new"
        if (tuple(response["design"]) != point or len(response["values"]) != 1
                or score["selected_type"] != expected_type):
            raise ValueError(f"{source}: action/response disagree at call {call}")
        selected_types[expected_type] += 1
        violation = response["values"][0][2] > 0
        unsafe = benchmark.violation_probability(point) > alpha
        observed_violations += violation
        true_infeasible += unsafe
        allocation = score.get("periodic_lcb_allocation")
        if allocation is not None:
            scheduled.append(call - 128 + 1)
            original = tuple(allocation["original_action_design"])
            actual_change = original != point
            expected_acquisition = (allocation["original_acquisition"]
                                    if allocation.get("risk_screen_fallback")
                                    else RULES[rule])
            if (score["acquisition"] != expected_acquisition
                    or allocation["action_changed"] != actual_change
                    or tuple(allocation["selected_design"]) != point):
                raise ValueError(f"{source}: inconsistent periodic-action record at call {call}")
            changed += actual_change
            outside_shortlist += point not in {
                tuple(action["design"]) for action in score["actions"]}
            original_types["repeat" if original in seen else "new"] += 1
            primary_objectives[allocation["primary_objective"]] += 1
            forced_observed_violations += violation
            forced_true_infeasible += unsafe
            objectives = benchmark.mean_response(point)[:2]
            forced_dominated += any(
                _dominates(benchmark.mean_response(previous)[:2], objectives)
                for previous in safe_seen)
            if rule == "feasible":
                count = allocation["eligible_new_designs"]
                screened_out = count == 0
                if (allocation["risk_screen_fallback"] != screened_out
                        or (not screened_out and
                            (expected_type != "new" or
                             allocation["selected_risk_feasibility_probability"] < .5))):
                    raise ValueError(f"{source}: inconsistent risk screen at call {call}")
                fallback += screened_out
                eligible_counts.append(count)
            elif any(name in allocation for name in (
                    "eligible_new_designs", "risk_screen_fallback")):
                raise ValueError(f"{source}: risk-blind arm has screening fields")
        elif score["acquisition"] in RULES.values():
            raise ValueError(f"{source}: periodic acquisition lacks allocation record")
        seen.add(point)
        if not unsafe:
            safe_seen.add(point)
    expected_schedule = list(range(4, 130, 4))
    if scheduled != expected_schedule or primary_objectives != {1: 16, 2: 16}:
        raise ValueError(f"{source}: periodic schedule or objective alternation changed")
    return {
        "learning_new_count": selected_types["new"],
        "learning_repeat_count": selected_types["repeat"],
        "learning_observed_G_positive_count": observed_violations,
        "learning_posthoc_true_chance_infeasible_count": true_infeasible,
        "periodic_steps": len(scheduled),
        "periodic_changed_actions": changed,
        "periodic_selected_outside_original_16_action_shortlist": outside_shortlist,
        "periodic_original_action_types": dict(original_types),
        "periodic_primary_objective_counts": dict(primary_objectives),
        "periodic_observed_G_positive_count": forced_observed_violations,
        "periodic_posthoc_true_chance_infeasible_count": forced_true_infeasible,
        "periodic_posthoc_dominated_by_previously_sampled_true_safe_count": forced_dominated,
        "risk_screen_fallback_count": fallback if rule == "feasible" else None,
        "risk_screen_eligible_new_count_min": min(eligible_counts) if eligible_counts else None,
        "risk_screen_eligible_new_count_mean":
            float(np.mean(eligible_counts)) if eligible_counts else None,
        "risk_screen_eligible_new_count_max": max(eligible_counts) if eligible_counts else None,
    }


def analyze(manifest, output):
    manifest, output = Path(manifest), Path(output)
    if output.exists():
        raise FileExistsError(output)
    entries = _read(manifest)["pairs"]
    keys = [(row["problem"], row["seed"]) for row in entries]
    if (len(entries) != 6 or len(set(keys)) != 6
            or set(keys) != set(product(PROBLEMS, SEEDS))):
        raise ValueError("manifest must contain the six fixed problem/seed pairs")
    paths = [_resolve(row[rule]) for row in entries for rule in RULES]
    if len(set(paths)) != 12:
        raise ValueError("comparison arms require twelve distinct output directories")

    pairs = []
    fields = (*QUALITY, "learning_new_count", "learning_repeat_count",
              "learning_observed_G_positive_count",
              "learning_posthoc_true_chance_infeasible_count",
              "periodic_observed_G_positive_count",
              "periodic_posthoc_true_chance_infeasible_count",
              "periodic_posthoc_dominated_by_previously_sampled_true_safe_count")
    for entry in sorted(entries, key=lambda row: (PROBLEMS.index(row["problem"]), row["seed"])):
        problem, seed = entry["problem"], entry["seed"]
        arms = {}
        protocols = {}
        for rule in RULES:
            source = _resolve(entry[rule])
            protocol, summary, benchmark = _check_arm(source, problem, seed, rule)
            protocols[rule] = protocol
            arms[rule] = _evaluate_arm(source, protocol, summary, benchmark)
            arms[rule]["action_allocation"] = _activity(source, benchmark, rule)
        configs = {rule: {key: value for key, value in protocols[rule]["config"].items()
                          if key != "action_allocation_rule"} for rule in RULES}
        if configs["blind"] != configs["feasible"]:
            raise ValueError(f"{problem}/{seed}: configs differ beyond the action rule")
        if _initial_responses(_resolve(entry["blind"])) != _initial_responses(
                _resolve(entry["feasible"])):
            raise ValueError(f"{problem}/{seed}: paired initialization responses differ")
        differences = {}
        for name in fields:
            def value(arm):
                return (QUALITY[name](arm) if name in QUALITY
                        else arm["action_allocation"][name])
            differences[name] = float(value(arms["feasible"]) - value(arms["blind"]))
        pairs.append({"problem": problem, "seed": seed,
                      "initial_128_responses_equal": True,
                      "blind": arms["blind"], "feasible": arms["feasible"],
                      "feasible_minus_blind": differences})

    result = {
        "manifest": str(manifest), "new_physical_responses": 0,
        "fixed_comparison": "Six pairs, each arm 128 initialization plus 129 learning vector responses, zero validation; only the periodic action rule differs.",
        "pairs": pairs,
        "paired_summary": {
            name: {"mean_difference": float(np.mean(values)),
                   "positive_pairs": sum(x > 0 for x in values),
                   "zero_pairs": sum(x == 0 for x in values),
                   "negative_pairs": sum(x < 0 for x in values)}
            for name in fields
            for values in [[pair["feasible_minus_blind"][name] for pair in pairs]]},
        "interpretation": "The true chance-infeasibility and dominance counts use Tan analytic truth only after actions were saved. K8 model-selected and same-pool oracle expected validated areas are post hoc diagnostics at 257 responses; no terminal validation was executed.",
    }
    write_json(output, result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = analyze(args.manifest, args.output)
    print(json.dumps({"new_physical_responses": 0,
                      "paired_summary": result["paired_summary"]}))


if __name__ == "__main__":
    main()
