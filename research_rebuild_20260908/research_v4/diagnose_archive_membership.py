"""Compare terminal pool membership rules conditional on saved learning data.

No model fitting, random draws, simulation calls or terminal reselection occur.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .candidates import _retain_archive
from .discrete import DiscreteDomain
from .fixed_search import _arrays, write_json
from .problem import Observation
from .statistics import ReplicateStatistics
from .tan_benchmarks import TanBenchmark
from .terminal import hypervolume_2d


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def chronological_pool_from_history(events, domain, actual_pool, *, alpha, archive_cap):
    """Restore original retention while preserving the final fresh candidates."""
    stats = ReplicateStatistics()
    for event in events:
        if event["event"] == "responses" and event["phase"] in ("initialization", "learning"):
            design = tuple(event["design"])
            for first, second, constraint in event["values"]:
                stats.update(Observation(design, (first, second), constraint))
    designs, _, counts, means, _, violations = _arrays(stats, domain)
    first_weights = np.linspace(.05, .95, 9)
    weights = np.column_stack((first_weights, 1. - first_weights))
    observed_range = np.ptp(means, axis=0)
    retained = _retain_archive(
        means, violations / counts, weights, means.min(axis=0),
        np.where(observed_range > 1e-12, observed_range, 1.), alpha, archive_cap)
    terminal = next(event for event in reversed(events) if event["event"] == "terminal_candidates")
    if terminal["archive_retained"] != len(retained):
        raise RuntimeError("saved terminal archive count differs from reconstructed retention")
    fresh = tuple(tuple(point) for point in actual_pool[len(retained):])
    if set(fresh).intersection(designs):
        raise RuntimeError("saved terminal fresh-candidate suffix contains a learned design")
    return tuple(designs[i] for i in retained) + fresh, stats.n_observations, len(retained)


def diagnose(folder):
    folder = Path(folder)
    protocol = _read(folder / "batch_protocol.json")
    batch = _read(folder / "batch_summary.json")
    if batch["logical_runs"] != protocol["expected_runs"]:
        raise RuntimeError("finish and summarize the complete batch before this conditional diagnostic")
    expected = {(problem, model, seed) for problem in protocol["problems"]
                for model in protocol["models"] for seed in protocol["seeds"][problem]}
    runs = [run for run in batch["runs"] if run["terminal_archive_rule"] == "predicted_front"]
    if len(runs) != len(expected) or {
            (run["problem"], run["model"], run["seed"]) for run in runs} != expected:
        raise RuntimeError("predicted-front completed runs differ from the planned comparisons")
    rows = []
    changes = dict(positive=0, zero=0, negative=0)
    for run in runs:
        directory = folder / run["path"]
        saved = _read(directory / "protocol.json")
        summary = _read(directory / "summary.json")
        selection = _read(directory / "selection.json")
        events = [json.loads(line) for line in
                  (directory / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        domain = DiscreteDomain(tuple(tuple(axis) for axis in saved["domain_levels"]))
        actual = tuple(tuple(point) for point in selection["pool_designs"])
        old, learning_calls, retained_count = chronological_pool_from_history(
            events, domain, actual, alpha=saved["alpha"], archive_cap=saved["config"]["archive_cap"])
        if learning_calls != sum(summary["phase_attempted"][phase]
                                 for phase in ("initialization", "learning")):
            raise RuntimeError(f"learning responses differ from saved call counts: {directory.name}")

        # Both candidate pools are fixed before evaluator-only truth is used.
        benchmark = TanBenchmark(run["problem"])
        front = set(benchmark.reference_designs())

        def hv(pool):
            values = [benchmark.mean_response(point)[:2] for point in pool
                      if benchmark.violation_probability(point) <= saved["alpha"]]
            return hypervolume_2d(np.asarray(values).reshape(-1, 2), saved["reference"])

        reference_hv = hv(front)
        old_ratio, actual_ratio = hv(old) / reference_hv, hv(actual) / reference_hv
        delta = actual_ratio - old_ratio
        changes["positive" if delta > 1e-12 else "negative" if delta < -1e-12 else "zero"] += 1
        old_front, actual_front = set(old).intersection(front), set(actual).intersection(front)
        rows.append({
            "problem": run["problem"], "model": run["model"], "seed": run["seed"],
            "path": run["path"], "learning_calls": learning_calls,
            "retained_archive_count": retained_count,
            "unchanged_fresh_candidate_count": len(actual) - retained_count,
            "old_counterfactual_pool_feasible_hv_ratio": old_ratio,
            "actual_pool_feasible_hv_ratio": actual_ratio,
            "actual_minus_old_hv_ratio": delta,
            "old_reference_front_count": len(old_front),
            "actual_reference_front_count": len(actual_front),
            "reference_front_added_count": len(actual_front - old_front),
            "reference_front_removed_count": len(old_front - actual_front),
        })
    report = {
        "conditional_comparisons": len(rows), "new_physical_calls": 0,
        "hv_ratio_change_counts": changes, "zero_tolerance": 1e-12, "runs": rows,
        "interpretation": "Terminal candidate-pool membership comparison conditional on each predicted-front run's saved learning responses and unchanged fresh candidates; no refitting, random draws, terminal reselection or new returned-set validation.",
    }
    write_json(folder / "same_history_membership.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    report = diagnose(parser.parse_args().folder)
    print(json.dumps(report["hv_ratio_change_counts"]))
    print("problem model seed old_pool_hv_pct actual_pool_hv_pct difference_pp front_added front_removed")
    for row in report["runs"]:
        print(row["problem"], row["model"], row["seed"],
              *(round(100 * row[name], 4) for name in (
                  "old_counterfactual_pool_feasible_hv_ratio", "actual_pool_feasible_hv_ratio",
                  "actual_minus_old_hv_ratio")),
              row["reference_front_added_count"], row["reference_front_removed_count"])
