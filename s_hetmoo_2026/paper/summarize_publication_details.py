"""Small publication tables from a completed GPU2 merge; no simulations.

Missing observations are never zero-filled. Summary statistics use recorded
values and expose their denominator; totals are blank unless every run records
the field. Only S-HetMOO's saved stage allocation is summarized.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path


FILES = {
    "phase4": "results_phase4_20seeds/phase4_runs.jsonl",
    "ed24": "results_ed24_v23_20seeds/ed24_runs.jsonl",
    "microgrid24": "results_microgrid24_caiso2024_20seeds/microgrid24_runs.jsonl",
    "ed24_gamma": "results_ed24_v23_20seeds/ed24_gamma_sweep.jsonl",
}


def read_completed_records(root):
    receipt = json.loads((root / "MERGE_SUMMARY.json").read_text(encoding="utf-8"))
    exp_cnt = receipt.get("expected_count")
    if (receipt.get("status") != "complete" or receipt.get("unresolved") != 0
            or exp_cnt not in (6320, 6440, 7160) or receipt.get("actual_count") != exp_cnt):
        raise ValueError(f"A complete corrected merge is required (got {exp_cnt})")
    by_type = {}
    for task_type, filename in FILES.items():
        records = [json.loads(line) for line in (root / filename).read_text(encoding="utf-8").splitlines()
                   if line.strip()]
        if len(records) != receipt["outputs"][task_type]["count"]:
            raise ValueError(f"Merged file count differs from completion record: {filename}")
        by_type[task_type] = records
    return by_type


def summarize_values(prefix, values, *, spread=False, total=False):
    recorded = []
    for value in values:
        if value is None:
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"Invalid recorded numerical value for {prefix}")
        recorded.append(value)
    result = {f"{prefix}_n_recorded": len(recorded),
              f"{prefix}_mean": statistics.mean(recorded) if recorded else None}
    if spread:
        result.update({f"{prefix}_sd": statistics.stdev(recorded) if len(recorded) > 1 else None,
                       f"{prefix}_min": min(recorded) if recorded else None,
                       f"{prefix}_max": max(recorded) if recorded else None})
    if total:
        result[f"{prefix}_total"] = sum(recorded) if len(recorded) == len(values) else None
    return result


def group_runs(records):
    groups = defaultdict(list)
    for record in records:
        groups[(record["problem"], record["budget"], record["method"])].append(record)
    for (problem, budget, method), rows in sorted(groups.items()):
        yield {"problem": problem, "budget": budget, "method": method, "n_runs": len(rows)}, rows


def synthetic_recommendations(records):
    rows = []
    for row, runs in group_runs(records):
        for field in ("n_rec", "n_feas", "max_viol"):
            row.update(summarize_values(field, [r.get(field) for r in runs], spread=True))
        row["empty_recommendation_runs"] = sum(r["n_rec"] == 0 for r in runs)
        # Existing IGD summaries exclude runs with no truly feasible return.
        # Preserve that statistic and expose its effective denominator.
        row["igd_n_recorded"] = sum(r["igd_feas"] is not None for r in runs)
        rows.append(row)
    return rows


def saved_allocations(by_type):
    rows = []
    for task_type in ("phase4", "ed24", "microgrid24"):
        selected = [r for r in by_type[task_type] if r["method"] == "S-HetMOO"]
        for row, runs in group_runs(selected):
            row = {"task_type": task_type, **row}
            for field in ("s2_new", "s2_rep", "s3_ocba"):
                values = [(r.get("extra") or {}).get(field) for r in runs]
                row.update(summarize_values(field, values, spread=True, total=True))
            rows.append(row)
    return rows


def engineering_costs(by_type):
    rows = []
    for task_type in ("ed24", "microgrid24", "ed24_gamma"):
        groups = defaultdict(list)
        for r in by_type[task_type]:
            # The dedicated ED threshold runner records gamma but no method or
            # problem strings; its task type identifies this fixed experiment.
            problem = "ED-Staff-24" if task_type == "ed24_gamma" else r["problem"]
            method = "S-HetMOO" if task_type == "ed24_gamma" else r["method"]
            groups[(problem, r["budget"], method, r.get("gamma"))].append(r)
        for (problem, budget, method, gamma), runs in sorted(groups.items()):
            origins = sorted({r["record_origin"] for r in runs})
            row = {"task_type": task_type, "problem": problem, "budget": budget,
                   "method": method, "gamma_term": gamma, "n_runs": len(runs),
                   "record_origin": ";".join(origins)}
            for source, label in (("total_evals", "optimization_evals"),
                                  ("oos_evals", "oos_evals"),
                                  ("total_physical_evals", "total_physical_evals")):
                row.update(summarize_values(label, [r.get(source) for r in runs], total=True))
            row.update(summarize_values("n_rec", [r.get("n_rec") for r in runs], spread=True))
            optimization_time = "wall_sec" if task_type == "ed24_gamma" else "wall_time_sec"
            for source, label in ((optimization_time, "optimization_wall_sec"),
                                  ("oos_wall_sec", "oos_wall_sec")):
                row.update(summarize_values(label, [r.get(source) for r in runs]))
            rows.append(row)
    return rows


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, help="Default: RESULTS_ROOT/publication_details")
    args = parser.parse_args()
    root = args.results_root.resolve()
    by_type = read_completed_records(root)
    tables = {
        "synthetic_recommendations.csv": synthetic_recommendations(by_type["phase4"]),
        "shetmoo_saved_allocation.csv": saved_allocations(by_type),
        "engineering_evaluation_costs.csv": engineering_costs(by_type),
    }
    out = args.out_dir.resolve() if args.out_dir else root / "publication_details"
    out.mkdir(parents=True, exist_ok=True)
    for filename, rows in tables.items():
        write_csv(out / filename, rows)
        print(f"TABLE_CREATED {out / filename} rows={len(rows)}", flush=True)


if __name__ == "__main__":
    main()
