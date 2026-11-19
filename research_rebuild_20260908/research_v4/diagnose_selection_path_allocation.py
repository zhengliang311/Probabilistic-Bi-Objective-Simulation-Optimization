"""Compare 128/512 selection paths on identical saved fantasies/evaluation paths."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .conditional_knowledge_gradient import conditional_path_kg
from .diagnose_conditional_kg import prepare
from .diagnose_knowledge_gradient import TERMINAL_SETTINGS, _stability
from .fixed_search import write_json
from .incumbent_policy import augment_with_incumbent
from .independent_conditional_utility import _mcse
from .prefix_utility_evaluation import evaluate_policy_prefixes
from .selection_path_extension import replay_extend_selection_paths


STATE = "RZDT2_isotropic"
PREVIOUS = Path("outputs/tan_split_kg_20260924_01")


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _evaluation_input(selection):
    return {**{key: value for key, value in selection.items() if key != "actions"},
            "actions_ranked": selection["actions"]}


def verify_historical_evaluation(evaluated, historical):
    """Exact replay identifies changed data or random streams before comparison."""
    for key in ("baseline_utility", "baseline_standard_error"):
        np.testing.assert_array_equal(evaluated[key], historical[key])
    actual = {row["action_index"]: row for row in evaluated["prefixes"][0]["actions_ranked"]}
    previous = next(prefix for prefix in historical["prefixes"] if prefix["n_fantasies"] == 8)
    if set(actual) != {row["action_index"] for row in previous["actions_ranked"]}:
        raise ValueError("historical action set changed")
    for row in previous["actions_ranked"]:
        for key in ("kg", "paired_gain", "kg_standard_error", "paired_gain_standard_error"):
            np.testing.assert_array_equal(actual[row["action_index"]][key], row[key])


def compare_path_samples(old_paths, new_paths, labels):
    """Compare each policy to its own A0 before differencing the configurations."""
    rows = []
    for action, kind in labels.items():
        row = {"action_index": int(action), "type": kind}
        for metric in old_paths:
            difference = new_paths[metric][action] - old_paths[metric][action]
            row.update({f"{metric}_difference": float(difference.mean()),
                        f"{metric}_difference_standard_error": _mcse(difference)})
        rows.append(row)
    return rows


def _policy_changes(old, new, n_fantasies=8):
    before = {row["action_index"]: row for row in old["actions"]}
    changes = []
    for row in new["actions"]:
        previous = before[row["action_index"]]
        np.testing.assert_array_equal(row["fantasy_objective_observations"],
                                      previous["fantasy_objective_observations"][:n_fantasies])
        np.testing.assert_array_equal(row["branch_probabilities"], previous["branch_probabilities"])
        counts = dict(actual_set_changes=0, greedy_set_changes=0, incumbent_decision_changes=0,
                      compared_branches=0)
        for fantasy in range(n_fantasies):
            for branch, mass in enumerate(row["branch_probabilities"]):
                if mass == 0.:
                    continue
                counts["compared_branches"] += 1
                for key, name in (("branch_selected_indices", "actual_set_changes"),
                                  ("branch_greedy_indices", "greedy_set_changes")):
                    counts[name] += set(row[key][fantasy][branch]) != set(previous[key][fantasy][branch])
                counts["incumbent_decision_changes"] += (
                    row["branch_used_incumbent"][fantasy][branch]
                    != previous["branch_used_incumbent"][fantasy][branch])
        changes.append({"action_index": row["action_index"], "type": row["type"], **counts})
    return changes


def calculate(output, previous=PREVIOUS):
    output, previous = Path(output), Path(previous)
    started = perf_counter()
    old_protocol = _read(previous / "protocol.json")
    history = _read(previous / f"{STATE}.json")
    state, actions, parameters, prior_file = prepare(STATE, Path(old_protocol["prior_diagnostic"]))
    labels = {row["action_index"]: row["type"] for row in actions}
    result_file = output / f"{STATE}.json"
    report = {"state": STATE, "source": state["source"], "prior_result_file": str(prior_file),
              "previous_result_file": str(previous / f"{STATE}.json"), "actions": actions,
              "selection_paths": [128, 512], "n_fantasies": 8, "evaluation_paths": 2048,
              "fit_seconds": state["fit_seconds"], "new_physical_calls": 0, "calculations": []}
    write_json(result_file, report)
    for repeat in range(2):
        before_repeat = perf_counter()
        old_file = previous / f"{STATE}_selection_{repeat + 1}.json"
        old = _read(old_file)
        entropy = [old_protocol["seed"], state["metadata"]["seed"], repeat]
        if old["stream_entropy"] != entropy:
            raise ValueError("saved selection entropy differs from the original protocol")
        streams = np.random.SeedSequence(entropy).spawn(3)
        print(json.dumps({"state": STATE, "repeat": repeat + 1, "stage": "selection_started"}), flush=True)
        before_replay = perf_counter()
        draws = replay_extend_selection_paths(
            parameters["objective_means"], parameters["objective_covariances"],
            parameters["risk_mean"], parameters["risk_covariance"],
            seed_sequence=streams[0], old_paths=128, total_paths=512)
        replay_seconds = perf_counter() - before_replay
        before_selection = perf_counter()
        selected = conditional_path_kg(
            **parameters, rng=np.random.default_rng(streams[0]),
            fantasy_rng=np.random.default_rng(streams[1]), selection_draws=draws,
            n_paths=512, n_fantasies=8, **TERMINAL_SETTINGS)
        del draws
        for row in selected["actions"]:
            row["type"] = labels[row["action_index"]]
        selected = augment_with_incumbent(selected)
        selection_seconds = perf_counter() - before_selection + replay_seconds
        changes = _policy_changes(old, selected)
        selection_file = output / f"{STATE}_selection_{repeat + 1}.json"
        selected.update(stream_entropy=entropy, replay_seconds=replay_seconds,
                        selection_seconds_including_replay=selection_seconds)
        write_json(selection_file, selected)
        print(json.dumps({"state": STATE, "repeat": repeat + 1, "stage": "evaluation_started",
                          "selection_seconds_including_replay": selection_seconds}), flush=True)
        old_evaluation = evaluate_policy_prefixes(
            **parameters, saved_calculation=_evaluation_input(old), rng=np.random.default_rng(streams[2]),
            prefixes=(8,), n_paths=2048, include_path_samples=True, **TERMINAL_SETTINGS)
        verify_historical_evaluation(old_evaluation, history["calculations"][repeat]["evaluation"])
        new_evaluation = evaluate_policy_prefixes(
            **parameters, saved_calculation=_evaluation_input(selected), rng=np.random.default_rng(streams[2]),
            prefixes=(8,), n_paths=2048, include_path_samples=True, **TERMINAL_SETTINGS)
        old_samples, new_samples = old_evaluation.pop("_path_samples"), new_evaluation.pop("_path_samples")
        differences = compare_path_samples(old_samples, new_samples, labels)
        del old_samples, new_samples
        record = {
            "repeat": repeat + 1, "stream_entropy": entropy,
            "old_selection_file": str(old_file), "new_selection_file": str(selection_file),
            "old_baseline_indices": old["baseline_indices"], "new_baseline_indices": selected["baseline_indices"],
            "baseline_members_added": sorted(set(selected["baseline_indices"]) - set(old["baseline_indices"])),
            "baseline_members_removed": sorted(set(old["baseline_indices"]) - set(selected["baseline_indices"])),
            "historical_evaluation_reproduced_exactly": True, "fantasy_prefix_unchanged": True,
            "policy_changes": changes, "paired_configuration_differences": differences,
            "old_evaluation": old_evaluation, "new_evaluation": new_evaluation,
            "posterior_terminal_solves": selected["posterior_terminal_solves"],
            "replay_seconds": replay_seconds, "selection_seconds_including_replay": selection_seconds,
            "total_seconds": perf_counter() - before_repeat,
        }
        report["calculations"].append(record)
        write_json(result_file, report)
        print(json.dumps({"state": STATE, "repeat": repeat + 1, "stage": "completed",
                          "seconds": record["total_seconds"],
                          "new_rankings": new_evaluation["prefixes"][0]["rankings"]}), flush=True)
    report["stability"] = {}
    for label in ("old", "new"):
        repeats = [record[f"{label}_evaluation"]["prefixes"][0] for record in report["calculations"]]
        report["stability"][label] = {"raw": _stability(*repeats, "raw", "kg"),
                                      "paired_gain": _stability(*repeats, "paired_gain", "paired_gain")}
    report["total_seconds"] = perf_counter() - started
    report["interpretation"] = (
        "Two corresponding numerical integrations of the same learning state and actions. "
        "Selection paths retain the original 128 prefix; eight fantasies and 2048 evaluation paths are shared. "
        "Each policy gain uses its own baseline set. Configuration-difference MCSE is paired over evaluation "
        "paths, conditional on the saved selection policies and fantasies. No physical optimization improvement is inferred.")
    write_json(result_file, report)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--previous", type=Path, default=PREVIOUS)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    write_json(args.output / "protocol.json", {
        "state": STATE, "previous": str(args.previous), "selection_paths": [128, 512],
        "n_fantasies": 8, "evaluation_paths": 2048, "paired_integrations": 2,
        "terminal_settings": TERMINAL_SETTINGS, "new_physical_calls": 0,
        "randomization": "Replay all original 128 selection paths and auxiliary draws, append 384 from the continued selection stream, and reuse the original first-eight fantasies and independent evaluation stream.",
        "scope": "Reevaluate saved 128-path policies and new 512-path policies on identical evaluation paths; no old-policy greedy recomputation, new physical responses or evaluator truth.",
    })
    report = calculate(args.output, args.previous)
    print(json.dumps({"state": STATE, "total_seconds": report["total_seconds"],
                      "stability": report["stability"]}), flush=True)


if __name__ == "__main__":
    main()
