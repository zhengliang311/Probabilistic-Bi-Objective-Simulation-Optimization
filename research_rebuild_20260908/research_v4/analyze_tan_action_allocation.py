"""Compare six saved Tan KG/periodic-exploration pairs without simulation.

Manifest arm paths are absolute or relative to the project root. Each arm
must have 128 initialization and 129 learning vector responses, with no
terminal validation yet. Tan analytic truth is used only for post hoc quality.
"""

import argparse
from collections import Counter
from dataclasses import asdict
from itertools import product
import json
from pathlib import Path

import numpy as np

from .analyze_tan_prospective_panel import (_evaluate_arm, _initial_responses,
                                            _read, _resolve, SAVED_CALLS)
from .run_tan_kg_pilot import REFERENCES
from .sequential_kg_search import SequentialKGConfig
from .tan_benchmarks import TanBenchmark
from .fixed_search import write_json


PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026092711, 2026092712)
METRICS = {
    "observed_archive_true_safe_hv_ratio":
        lambda arm: arm["observed_archive_true_safe_hv_ratio"],
    "true_oracle_greedy_expected_validated_hv_ratio":
        lambda arm: arm["true_oracle_greedy_terminal"][
            "expected_true_safe_validated_hv_ratio"],
    "model_terminal_posthoc_expected_validated_hv_ratio":
        lambda arm: arm["model_terminal"]["expected_true_safe_validated_hv_ratio"],
}


def _check_arm(source, problem, seed, rule):
    protocol, summary = _read(source / "protocol.json"), _read(source / "summary.json")
    benchmark = TanBenchmark(problem)
    expected_config = asdict(SequentialKGConfig(
        kg_numeric_rule="explicit_active", all_zero_paired_fallback=True,
        candidate_rule="coordinate", shortlist_rule="terminal_support",
        action_allocation_rule="baseline" if rule == "baseline" else "periodic_lcb_c16"))
    if (protocol["config"] != expected_config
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
        raise ValueError(f"{source}: arm does not match the fixed action-allocation panel")
    return protocol, summary, benchmark


def _allocation_activity(source, rule):
    initial, learning, scores = [], {}, []
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["event"] == "responses":
                if row["phase"] == "initialization":
                    initial.append(row)
                elif row["phase"] == "learning":
                    learning[row["completed"] - 1] = row
            elif row["event"] == "action_scores":
                scores.append(row)
    expected = list(range(128, SAVED_CALLS))
    if (len(initial) != 128 or len(learning) != 129
            or [row["calls"] for row in scores] != expected
            or sorted(learning) != expected):
        raise ValueError(f"{source}: incomplete learning action/response sequence")
    seen = {tuple(row["design"]) for row in initial}
    forced_steps, changed, not_shortlisted, violations = [], 0, 0, 0
    original_types, primary_objectives = Counter(), Counter()
    for row in scores:
        call = row["calls"]
        selected = tuple(row["selected_design"])
        response = learning[call]
        if (tuple(response["design"]) != selected or len(response["values"]) != 1
                or row["selected_type"] != ("repeat" if selected in seen else "new")):
            raise ValueError(f"{source}: action and physical response disagree at call {call}")
        allocation = row.get("periodic_lcb_allocation")
        if allocation is not None:
            forced_steps.append(call - 128 + 1)
            original = tuple(allocation["original_action_design"])
            actual_change = original != selected
            if (row["acquisition"] != "periodic_lcb_c16"
                    or allocation["action_changed"] != actual_change):
                raise ValueError(f"{source}: inconsistent forced-action record at call {call}")
            changed += actual_change
            original_types["repeat" if original in seen else "new"] += 1
            primary_objectives[allocation["primary_objective"]] += 1
            not_shortlisted += selected not in {
                tuple(action["design"]) for action in row["actions"]}
            violations += response["values"][0][2] > 0
        elif row["acquisition"] == "periodic_lcb_c16":
            raise ValueError(f"{source}: forced acquisition lacks its diagnostic record")
        seen.add(selected)
    scheduled = list(range(4, 130, 4)) if rule == "explore" else []
    if forced_steps != scheduled:
        raise ValueError(f"{source}: periodic action schedule differs from the fixed rule")
    return {
        "scheduled_forced_steps": len(scheduled),
        "triggered_forced_steps": len(forced_steps),
        "forced_schedule_exact": forced_steps == scheduled,
        "forced_changed_actions": changed,
        "forced_selected_outside_original_16_action_shortlist": not_shortlisted,
        "forced_original_action_types": dict(original_types),
        "forced_primary_objective_counts": dict(primary_objectives),
        "forced_evaluation_violations": violations,
        "all_learning_evaluation_violations": sum(
            learning[call]["values"][0][2] > 0 for call in expected),
    }


def analyze(manifest, output):
    manifest, output = Path(manifest), Path(output)
    if output.exists():
        raise FileExistsError(output)
    entries = _read(manifest)["pairs"]
    keys = [(row["problem"], row["seed"]) for row in entries]
    if len(entries) != 6 or set(keys) != set(product(PROBLEMS, SEEDS)):
        raise ValueError("manifest must contain the six fixed problem/seed pairs")
    paths = [_resolve(row[rule]) for row in entries
             for rule in ("baseline", "explore")]
    if len(set(paths)) != 12:
        raise ValueError("comparison arms require distinct saved directories")

    pairs = []
    for entry in sorted(entries, key=lambda row: (PROBLEMS.index(row["problem"]), row["seed"])):
        problem, seed = entry["problem"], entry["seed"]
        arms = {}
        for rule in ("baseline", "explore"):
            source = _resolve(entry[rule])
            protocol, summary, benchmark = _check_arm(source, problem, seed, rule)
            arms[rule] = _evaluate_arm(source, protocol, summary, benchmark)
            arms[rule]["action_allocation"] = _allocation_activity(source, rule)
        if _initial_responses(_resolve(entry["baseline"])) != _initial_responses(
                _resolve(entry["explore"])):
            raise ValueError(f"{problem}/{seed}: paired initialization responses differ")
        differences = {name: float(fn(arms["explore"]) - fn(arms["baseline"]))
                       for name, fn in METRICS.items()}
        differences.update({
            "selected_new_count": (arms["explore"]["learning_activity"]["selected_new_count"]
                                   - arms["baseline"]["learning_activity"]["selected_new_count"]),
            "selected_repeat_count":
                (arms["explore"]["learning_activity"]["selected_repeat_count"]
                 - arms["baseline"]["learning_activity"]["selected_repeat_count"]),
            "learning_evaluation_violations":
                (arms["explore"]["action_allocation"]["all_learning_evaluation_violations"]
                 - arms["baseline"]["action_allocation"]["all_learning_evaluation_violations"]),
            "forced_changed_actions":
                (arms["explore"]["action_allocation"]["forced_changed_actions"]
                 - arms["baseline"]["action_allocation"]["forced_changed_actions"]),
            "forced_evaluation_violations":
                (arms["explore"]["action_allocation"]["forced_evaluation_violations"]
                 - arms["baseline"]["action_allocation"]["forced_evaluation_violations"]),
        })
        pairs.append({"problem": problem, "seed": seed,
                      "initial_128_responses_equal": True,
                      "baseline": arms["baseline"], "explore": arms["explore"],
                      "explore_minus_baseline": differences})

    result = {
        "manifest": str(manifest), "new_physical_responses": 0,
        "fixed_comparison": "same coordinate candidates, terminal-support shortlist, models, KG, 257 vector responses per arm; only the periodic action-allocation rule differs",
        "pairs": pairs,
        "paired_summary": {
            name: {"mean_difference": float(np.mean(values)),
                   "positive_pairs": sum(value > 0 for value in values),
                   "negative_pairs": sum(value < 0 for value in values)}
            for name in (*METRICS, "selected_new_count", "selected_repeat_count",
                         "learning_evaluation_violations", "forced_changed_actions",
                         "forced_evaluation_violations")
            for values in [[row["explore_minus_baseline"][name] for row in pairs]]},
        "interpretation": "The forced rule acts on every fourth learning call and searches the full fresh candidate pool; it can select outside the scored 16-action shortlist. Violations count observed G>0 on those single-response calls. The K8 sets and expected 512-response validation-retained areas are hypothetical saved-257 terminal diagnostics, not completed 8192-response optimization or realized validation. Analytic benchmark truth enters only after each model-selected set is fixed.",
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
