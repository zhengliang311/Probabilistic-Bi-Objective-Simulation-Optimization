"""Collect the fixed twelve development runs, including continued histories."""

import argparse
from collections import Counter
import json
from pathlib import Path

from .fixed_search import write_json


def summarize(folder):
    folder = Path(folder)
    protocol = json.loads((folder / "batch_protocol.json").read_text(encoding="utf-8"))
    expected = {(p, m, s) for p in protocol["problems"] for m in protocol["models"]
                for s in protocol["seeds"][p]}
    records, interrupted, fresh_calls = {}, [], 0
    for directory in sorted(folder.iterdir()):
        if not directory.is_dir() or not (directory / "protocol.json").exists():
            continue
        run_protocol = json.loads((directory / "protocol.json").read_text(encoding="utf-8"))
        result_file = directory / "summary.json"
        if not result_file.exists():
            result_file = directory / "failure.json"
            if not result_file.exists():
                raise RuntimeError(f"run still incomplete: {directory.name}")
        result = json.loads(result_file.read_text(encoding="utf-8"))
        fresh_calls += result.get("fresh_attempted", result["attempted"])
        if result_file.name == "failure.json":
            interrupted.append({"path": directory.name, **result})
            continue
        metadata = run_protocol["metadata"]
        key = (metadata["problem"], metadata["model"], metadata["seed"])
        if key in records:
            raise RuntimeError(f"duplicate complete result for {key}; do not select by quality")
        # Reconcile actual logged vector responses with the completed-run ledger.
        counts = Counter()
        for line in (directory / "events.jsonl").read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row["event"] == "responses":
                counts[row["phase"]] += len(row["values"])
        if dict(counts) != result["phase_attempted"] or sum(counts.values()) != result["completed"]:
            raise RuntimeError(f"raw-response count differs from ledger: {directory.name}")
        evaluation = json.loads((directory / "evaluation.json").read_text(encoding="utf-8"))
        records[key] = {"problem": key[0], "model": key[1], "seed": key[2],
                        "path": directory.name, "calls": result["attempted"],
                        "wall_seconds": result["wall_seconds"],
                        "phase_calls": result["phase_attempted"], **evaluation}
    if set(records) != expected:
        raise RuntimeError(f"missing logical runs: {expected - set(records)}")
    if fresh_calls != sum(row["calls"] for row in records.values()):
        raise RuntimeError("continued prefixes were omitted or double-counted")
    ordered = [records[key] for key in sorted(records)]
    report = {"logical_runs": len(records), "new_physical_calls": fresh_calls,
              "unsafe_return_runs": sum(row["returned_unsafe_count"] > 0 for row in ordered),
              "empty_return_runs": sum(row["empty_return"] for row in ordered),
              "safe_and_90percent_runs": sum(row["safe_and_90percent_hv"] for row in ordered),
              "interrupted_execution_records": interrupted, "runs": ordered,
              "interpretation": "two development runs per problem/model, with numerical repairs recorded; not a confirmatory comparison"}
    write_json(folder / "batch_summary.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    result = summarize(parser.parse_args().folder)
    print(json.dumps({key: value for key, value in result.items()
                      if key not in ("runs", "interrupted_execution_records")}))
    for row in result["runs"]:
        print(row["problem"], row["model"], row["seed"],
              round(100 * row["returned_feasible_hv_ratio"], 4), row["returned_unsafe_count"])
