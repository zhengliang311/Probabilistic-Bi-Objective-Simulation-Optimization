"""Post hoc analysis of the fixed six-pair Tan candidate-search experiment.

Each arm is a completed 128-initialization + 129-learning response history.
The candidate pool and hypothetical terminal choice are replayed from its saved
models and random streams. Tan analytic truth is consulted only afterward.
No simulator or validation responses are requested.
Manifest arm paths are absolute or relative to the project root.
"""

import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr
from scipy.stats import binom

from .candidates import draw_joint
from .fixed_search import _arrays, write_json
from .profile_saved_sequential_kg import prepare_saved_acquisition
from .run_tan_kg_pilot import REFERENCES
from .sequential_kg_search import SequentialKGConfig
from .tan_benchmarks import TanBenchmark
from .terminal import (greedy_terminal_selection, hypervolume_2d,
                       retained_hypervolume_paths)
from .terminal_archive import replace_terminal_archive


PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026092701, 2026092702)
SAVED_CALLS = 257


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _expected_config(rule):
    return SequentialKGConfig(
        kg_numeric_rule="explicit_active", all_zero_paired_fallback=True,
        candidate_rule="coordinate" if rule == "candidate" else "baseline",
        shortlist_rule="terminal_support" if rule == "candidate" else "baseline")


def _check_arm(source, problem, seed, rule):
    protocol, summary = _read(source / "protocol.json"), _read(source / "summary.json")
    benchmark = TanBenchmark(problem)
    expected_phases = {"initialization": 128, "learning": 129}
    if (SequentialKGConfig(**protocol["config"]) != _expected_config(rule)
            or protocol["seed"] != seed
            or protocol["metadata"] != {"problem": problem, "model": "isotropic"}
            or protocol["domain_levels"] != [list(axis) for axis in benchmark.domain.levels]
            or protocol["reference"] != list(REFERENCES[problem])
            or protocol["alpha"] != benchmark.spec.max_violation_probability
            or summary["status"] != "paused_learning"
            or summary["attempted"] != SAVED_CALLS
            or summary["completed"] != SAVED_CALLS
            or summary["phase_attempted"] != expected_phases
            or summary["validation_calls"] != 0):
        raise ValueError(f"{source}: arm does not match the fixed 257-response panel")
    return protocol, summary, benchmark


def _expected_true_retained_ratio(objectives, risks, indices, reference, front_hv,
                                  cutoff, n_validation, alpha):
    selected = np.asarray(indices, dtype=int)
    retention = (risks[selected] <= alpha) * binom.cdf(
        cutoff, n_validation, risks[selected])
    expected = retained_hypervolume_paths(
        objectives[selected][None, :, :], retention[None, :], reference)[0]
    return float(expected / front_hv)


def _pass_probability(objectives, risks, indices, reference, front_hv, cutoff,
                      n_validation, alpha, target_ratio=.9):
    selected = np.asarray(indices, dtype=int)
    retention = (risks[selected] <= alpha) * binom.cdf(
        cutoff, n_validation, risks[selected])
    probability = 0.
    for outcome in product((False, True), repeat=len(selected)):
        kept = np.asarray(outcome, dtype=bool)
        mass = np.prod(np.where(kept, retention, 1 - retention))
        if hypervolume_2d(objectives[selected[kept]], reference) >= target_ratio * front_hv:
            probability += float(mass)
    return probability


def _terminal_assessment(objectives, risks, selected, pool, reference, front_hv,
                         cutoff, config, alpha):
    selected = np.asarray(selected, dtype=int)
    safe = risks[selected] <= alpha
    return {
        "designs": [list(pool[int(i)]) for i in selected],
        "selected_count": len(selected),
        "true_safe_count": int(np.count_nonzero(safe)),
        "true_safe_prevalidation_hv_ratio":
            hypervolume_2d(objectives[selected[safe]], reference) / front_hv,
        "expected_true_safe_validated_hv_ratio": _expected_true_retained_ratio(
            objectives, risks, selected, reference, front_hv, cutoff,
            config.validation_replications, alpha),
        "probability_true_safe_validated_hv_at_least_90pct": _pass_probability(
            objectives, risks, selected, reference, front_hv, cutoff,
            config.validation_replications, alpha),
    }


def _learning_activity(source):
    candidates, actions = [], []
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["event"] == "candidate":
                candidates.append(row)
            elif row["event"] == "action_scores":
                actions.append(row)
    expected_calls = list(range(128, SAVED_CALLS))
    if ([row["calls"] for row in candidates] != expected_calls
            or [row["calls"] for row in actions] != expected_calls):
        raise ValueError(f"{source}: expected 129 paired candidate/action events")
    pool_sizes = [row["pool_size"] for row in candidates]
    shortlist_counts = [Counter(item["type"] for item in row["actions"])
                        for row in actions]
    selected = Counter(row["selected_type"] for row in actions)
    if set(selected) - {"new", "repeat"}:
        raise ValueError(f"{source}: unknown learning action type")
    return {
        "pool_size_mean": float(np.mean(pool_sizes)),
        "pool_size_min": min(pool_sizes), "pool_size_max": max(pool_sizes),
        "candidate_seconds_sum": sum(row["candidate_seconds"] for row in candidates),
        "coordinate_seconds_sum": sum(row.get("coordinate_seconds", 0.)
                                      for row in candidates),
        "coordinate_model_prediction_calls_sum": sum(
            row.get("coordinate_model_prediction_calls", 0) for row in candidates),
        "coordinate_model_prediction_rows_sum": sum(
            row.get("coordinate_model_prediction_rows", 0) for row in candidates),
        "shortlist_8_new_8_repeat_steps": sum(
            counts == {"new": 8, "repeat": 8} for counts in shortlist_counts),
        "shortlist_steps": len(shortlist_counts),
        "all_shortlists_8_new_8_repeat": all(
            counts == {"new": 8, "repeat": 8} for counts in shortlist_counts),
        "selected_new_count": selected["new"],
        "selected_repeat_count": selected["repeat"],
        "selection_seconds_sum": sum(row["selection_seconds"] for row in actions),
        "evaluation_seconds_sum": sum(row["evaluation_seconds"] for row in actions),
    }


def _evaluate_arm(source, protocol, summary, benchmark):
    state = prepare_saved_acquisition(source, expected_calls=SAVED_CALLS)
    config = state["config"]
    domain = benchmark.domain
    archive, _, counts, means, _, violations = _arrays(state["statistics"], domain)
    reference = np.asarray(protocol["reference"], dtype=float)
    alpha = protocol["alpha"]
    proposal = replace_terminal_archive(
        state["proposal"], domain, archive, means, violations / counts,
        state["objectives"], state["risk"], alpha=alpha,
        archive_cap=config.archive_cap)
    pool = proposal.pool_designs

    # This is the saved-state version of finalize_sequential_kg's terminal
    # decision. The terminal stream is untouched by acquisition replay.
    objective_paths = np.stack([
        draw_joint(model, proposal.normalized, state["rngs"]["terminal"], 128)
        for model in state["objectives"]], axis=2)
    risk_paths = ndtr(draw_joint(
        state["risk"], proposal.normalized, state["rngs"]["terminal"],
        128, risk=True))
    settings = dict(max_selected=config.max_selected,
                    n_validation=config.validation_replications,
                    alpha=alpha, delta=config.delta)
    model_selection = greedy_terminal_selection(
        objective_paths, risk_paths, reference, **settings)

    # Analytic truth enters only after the candidate pool and model-selected
    # terminal set have been fixed by saved working models and streams.
    front_hv = hypervolume_2d(
        [benchmark.mean_response(point)[:2] for point in benchmark.reference_designs()], reference)
    archive_safe = [benchmark.mean_response(point)[:2] for point in archive
                    if benchmark.violation_probability(point) <= alpha]
    true_objectives = np.asarray([benchmark.mean_response(point)[:2] for point in pool])
    true_risks = np.asarray([benchmark.violation_probability(point) for point in pool])
    oracle_selection = greedy_terminal_selection(
        true_objectives[None, :, :], true_risks[None, :], reference, **settings)
    if model_selection.cutoff != oracle_selection.cutoff:
        raise ValueError("terminal selectors disagree on the fixed validation cutoff")
    cutoff = model_selection.cutoff
    return {
        "source": str(source), "physical_responses": summary["completed"],
        "learning_designs": len(archive), "validation_responses": 0,
        "wall_seconds": summary["wall_seconds"],
        "learning_activity": _learning_activity(source),
        "pool_size": len(pool),
        "coordinate_added": state["proposal"].diagnostics.get("coordinate_added", 0),
        "terminal_archive_replaced": proposal.diagnostics["archive_replaced"],
        "full_true_feasible_front_hv": front_hv,
        "observed_archive_true_safe_hv_ratio":
            hypervolume_2d(archive_safe, reference) / front_hv,
        "validation_cutoff": cutoff,
        "model_terminal": _terminal_assessment(
            true_objectives, true_risks, model_selection.indices, pool,
            reference, front_hv, cutoff, config, alpha),
        "true_oracle_greedy_terminal": _terminal_assessment(
            true_objectives, true_risks, oracle_selection.indices, pool,
            reference, front_hv, cutoff, config, alpha),
    }


def _initial_responses(source):
    rows = []
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            event = json.loads(line)
            if event["event"] == "responses" and event["phase"] == "initialization":
                rows.append((event["design"], event["values"]))
    if len(rows) != 128:
        raise ValueError(f"{source}: expected 128 initialization responses")
    return rows


def _resolve(path):
    path = Path(path)
    return path if path.is_absolute() else Path(__file__).resolve().parents[1] / path


def analyze(manifest, output):
    manifest, output = Path(manifest), Path(output)
    if output.exists():
        raise FileExistsError(output)
    entries = _read(manifest)["pairs"]
    expected = set(product(PROBLEMS, SEEDS))
    actual = [(row["problem"], row["seed"]) for row in entries]
    if len(entries) != 6 or set(actual) != expected or len(set(actual)) != 6:
        raise ValueError("manifest must contain exactly the six fixed problem/seed pairs")
    paths = [_resolve(row[rule]) for row in entries
             for rule in ("baseline", "candidate")]
    if len(set(paths)) != 12:
        raise ValueError("each comparison arm requires its own saved output directory")

    results = []
    fields = {
        "observed_archive_true_safe_hv_ratio":
            lambda arm: arm["observed_archive_true_safe_hv_ratio"],
        "true_oracle_greedy_expected_validated_hv_ratio":
            lambda arm: arm["true_oracle_greedy_terminal"][
                "expected_true_safe_validated_hv_ratio"],
        "model_terminal_posthoc_expected_validated_hv_ratio":
            lambda arm: arm["model_terminal"]["expected_true_safe_validated_hv_ratio"],
    }
    activity_fields = (
        "pool_size_mean", "candidate_seconds_sum", "coordinate_seconds_sum",
        "coordinate_model_prediction_calls_sum", "coordinate_model_prediction_rows_sum",
        "selection_seconds_sum", "evaluation_seconds_sum",
        "selected_new_count", "selected_repeat_count")
    for entry in sorted(entries, key=lambda row: (PROBLEMS.index(row["problem"]), row["seed"])):
        problem, seed = entry["problem"], entry["seed"]
        arms = {}
        for rule in ("baseline", "candidate"):
            source = _resolve(entry[rule])
            protocol, summary, benchmark = _check_arm(source, problem, seed, rule)
            arms[rule] = _evaluate_arm(source, protocol, summary, benchmark)
        base_source, candidate_source = (_resolve(entry[rule])
                                         for rule in ("baseline", "candidate"))
        if _initial_responses(base_source) != _initial_responses(candidate_source):
            raise ValueError(f"{problem}/{seed}: paired initialization responses differ")
        differences = {name: float(fn(arms["candidate"]) - fn(arms["baseline"]))
                       for name, fn in fields.items()}
        activity_differences = {
            name: arms["candidate"]["learning_activity"][name]
                  - arms["baseline"]["learning_activity"][name]
            for name in activity_fields}
        results.append({"problem": problem, "seed": seed,
                        "initial_128_responses_equal": True,
                        "baseline": arms["baseline"], "candidate": arms["candidate"],
                        "candidate_minus_baseline": differences,
                        "activity_candidate_minus_baseline": activity_differences})

    def summarize(rows):
        summary = {}
        for name in fields:
            values = [row["candidate_minus_baseline"][name] for row in rows]
            summary[name] = {
                "mean_difference": float(np.mean(values)),
                "positive_pairs": sum(value > 0 for value in values),
                "zero_pairs": sum(value == 0 for value in values),
                "negative_pairs": sum(value < 0 for value in values),
            }
        return summary

    result = {
        "manifest": str(manifest), "new_physical_responses": 0,
        "comparison": "six fixed problem/seed pairs at 257 complete vector responses per arm",
        "fixed_settings": {"problems": list(PROBLEMS), "seeds": list(SEEDS),
                           "calls_per_arm": SAVED_CALLS, "initialization_calls": 128,
                           "learning_calls": 129, "validation_calls": 0,
                           "max_selected": 8, "validation_replications": 512,
                           "alpha": .05, "delta": .05},
        "arm_rules": {
            "baseline": {"candidate_rule": "baseline", "shortlist_rule": "baseline"},
            "candidate": {"candidate_rule": "coordinate",
                          "shortlist_rule": "terminal_support"}},
        "pairs": results,
        "paired_summary": summarize(results),
        "paired_activity_mean_difference": {
            name: float(np.mean([row["activity_candidate_minus_baseline"][name]
                                 for row in results])) for name in activity_fields},
        "paired_summary_by_problem": {
            problem: summarize([row for row in results if row["problem"] == problem])
            for problem in PROBLEMS},
        "interpretation": "Saved 257-response hypothetical terminal diagnostic, not a completed 8192-response run or independent final validation. The finalization candidate pool, model terminal sample stream and K-point selector are replayed without writing selection.json. Tan analytic objectives and violation probabilities enter only after the model-selected set is fixed, to assess archive area and expected true-safe validated area. The true-oracle greedy set uses the same pool but selects with analytic truth and is diagnostic, not a feasible learner. Each terminal expectation integrates independent 512-response binomial validation retention; no validation responses are generated. Activity is read from each arm's 129 logged learning steps; coordinate_seconds is included in candidate_seconds and must not be added to it. Paired differences describe six development pairs, without inferential claims.",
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
