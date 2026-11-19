"""Summarize paired, fixed-budget origin, weight or terminal-archive comparisons."""

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean

from .fixed_search import write_json


HV_FIELDS = (
    "archive_feasible_hv_ratio", "terminal_pool_feasible_hv_ratio",
    "selected_feasible_hv_ratio", "returned_feasible_hv_ratio",
)
COMPARISON_FIELDS = (*HV_FIELDS, "selected_unsafe_count", "returned_unsafe_count",
                     "selected_count", "returned_count", "wall_seconds")


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _logged_counts(directory, result, problem):
    counts, regions, seen = Counter(), Counter(), set()
    for line in (directory / "events.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["event"] == "responses":
            counts[row["phase"]] += len(row["values"])
        elif row["event"] == "decision" and row["phase"] != "validation":
            design = tuple(row["design"])
            if row["phase"] == "learning" and design not in seen:
                regions["low_x1_le15" if design[0] <= 15 else
                        "high_x1_ge85" if design[0] >= 85 else "middle"] += 1
            seen.add(design)
    if sum(counts.values()) != result["completed"]:
        raise RuntimeError(f"raw-response count differs from ledger: {directory.name}")
    if (sum(result["phase_attempted"].values()) != result["attempted"]
            or (result["attempted"] == result["completed"]
                and dict(counts) != result["phase_attempted"])):
        raise RuntimeError(f"phase-response count differs from ledger: {directory.name}")
    if problem not in ("RZDT1", "RZDT2"):
        return None
    return {**{name: regions[name] for name in ("low_x1_le15", "high_x1_ge85", "middle")},
            "total": sum(regions.values())}


def summarize(folder):
    folder = Path(folder)
    protocol = _read(folder / "batch_protocol.json")
    comparison_field = protocol.get("comparison_field", "origin_rule")
    levels = protocol.get("comparison_levels", ["observed", "sample_min"])
    baseline, alternative = levels
    difference_name = f"{alternative}_minus_{baseline}"
    key_names = ("problem", "model", comparison_field, "seed")
    expected = {(p, m, level, seed) for p in protocol["problems"]
                for m in protocol["models"] for level in levels
                for seed in protocol["seeds"][p]}
    if len(expected) != protocol["expected_runs"]:
        raise RuntimeError("batch dimensions differ from expected_runs")
    records, interrupted, physical_calls = {}, [], 0
    for directory in sorted(folder.iterdir()):
        if not directory.is_dir() or not (directory / "protocol.json").exists():
            continue
        run_protocol = _read(directory / "protocol.json")
        metadata = run_protocol["metadata"]
        key = tuple(metadata[name] for name in key_names)
        run_metadata = dict(zip(key_names, key))
        if comparison_field == "weight_rule":
            run_metadata["origin_rule"] = metadata["origin_rule"]
        elif comparison_field == "terminal_archive_rule":
            for name in ("origin_rule", "weight_rule"):
                if metadata[name] != protocol[name]:
                    raise RuntimeError(f"fixed {name} differs from batch protocol: {directory.name}")
                run_metadata[name] = metadata[name]
        if key not in expected:
            raise RuntimeError(f"unexpected logical run: {key}")
        result_file = directory / "summary.json"
        if not result_file.exists():
            result_file = directory / "failure.json"
        if not result_file.exists():
            raise RuntimeError(f"run still incomplete: {directory.name}")
        result = _read(result_file)
        fresh = result.get("fresh_attempted", result["attempted"])
        physical_calls += fresh
        regions = _logged_counts(directory, result, key[0])
        if result_file.name == "failure.json":
            interrupted.append({"path": directory.name, **run_metadata, **result})
            continue
        if key in records:
            raise RuntimeError(f"duplicate complete result for {key}; do not select by quality")
        evaluation = _read(directory / "evaluation.json")
        records[key] = {
            **run_metadata,
            "path": directory.name, "calls": result["attempted"], "fresh_calls": fresh,
            "phase_calls": result["phase_attempted"], "wall_seconds": result["wall_seconds"],
            "postinitialization_new_design_counts": regions,
            **{name: value for name, value in evaluation.items()
               if name not in ("selected_truth", "interpretation")},
        }
    if set(records) != expected:
        raise RuntimeError(f"missing logical runs: {sorted(expected - set(records))}")
    if physical_calls != sum(row["calls"] for row in records.values()):
        raise RuntimeError("continued prefixes were omitted or double-counted")

    paired, groups = [], []
    for problem in protocol["problems"]:
        for model in protocol["models"]:
            for seed in protocol["seeds"][problem]:
                before, after = (records[problem, model, level, seed] for level in levels)
                difference = {name: after[name] - before[name] for name in COMPARISON_FIELDS}
                if problem in ("RZDT1", "RZDT2"):
                    difference["postinitialization_new_design_counts"] = {
                        name: after["postinitialization_new_design_counts"][name]
                              - before["postinitialization_new_design_counts"][name]
                        for name in before["postinitialization_new_design_counts"]}
                paired.append({"problem": problem, "model": model, "seed": seed,
                               difference_name: difference})
            group = {"problem": problem, "model": model, "seed_blocks": len(protocol["seeds"][problem])}
            for level in levels:
                rows = [records[problem, model, level, seed] for seed in protocol["seeds"][problem]]
                group[level] = {name: mean(row[name] for row in rows) for name in COMPARISON_FIELDS}
                if problem in ("RZDT1", "RZDT2"):
                    group[level]["postinitialization_new_design_counts"] = {
                        name: mean(row["postinitialization_new_design_counts"][name] for row in rows)
                        for name in rows[0]["postinitialization_new_design_counts"]}
            group[difference_name] = {
                name: group[alternative][name] - group[baseline][name] for name in COMPARISON_FIELDS}
            groups.append(group)
    ordered = [records[key] for key in sorted(records)]
    report = {
        "logical_runs": len(records), "new_physical_calls": physical_calls,
        "unsafe_return_runs": sum(row["returned_unsafe_count"] > 0 for row in ordered),
        "empty_return_runs": sum(row["empty_return"] for row in ordered),
        "safe_and_90percent_runs": sum(row["safe_and_90percent_hv"] for row in ordered),
        "interrupted_execution_records": interrupted, "runs": ordered,
        "paired_differences": paired, "problem_model_means": groups,
        "interpretation": f"Two fresh development seed blocks per problem/model/{comparison_field.removesuffix('_rule')}; differences describe this batch, not a confirmatory comparison. Region counts are evaluation-only diagnostics.",
    }
    if "comparison_field" in protocol:
        report.update(comparison_field=comparison_field, comparison_levels=levels)
    write_json(folder / "batch_summary.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    report = summarize(parser.parse_args().folder)
    print(json.dumps({name: report[name] for name in ("logical_runs", "new_physical_calls",
                     "unsafe_return_runs", "safe_and_90percent_runs")}))
    baseline, alternative = report.get("comparison_levels", ["observed", "sample_min"])
    print(f"problem model {baseline}_returned_hv_pct {alternative}_returned_hv_pct difference_pp")
    for row in report["problem_model_means"]:
        metric = "returned_feasible_hv_ratio"
        print(row["problem"], row["model"],
              *(round(100 * row[level][metric], 4)
                for level in (baseline, alternative, f"{alternative}_minus_{baseline}")))
