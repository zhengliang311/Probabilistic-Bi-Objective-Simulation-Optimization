"""Zero-conflict server-side merger & strict validator for OR-v6 (7,160 total records = 7,000 fresh + 160 derived)."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from cluster import verify_and_merge_or_v3 as previous
from cluster.or_v6_20261126.build_or_v6_manifests import WAVES, build_all

ARCHIVE_FILES = {
    **previous.ARCHIVE_FILES,
    "ablation": Path("results_ablations_sensitivity_20seeds/ablations_sensitivity_runs.jsonl"),
}


def validate_record(record: dict, item: dict, where: str) -> None:
    previous._validate_record(record, item, where, archived=False)
    if item["task_type"] not in ("ed24", "microgrid24", "ed24_gamma"):
        return
    risks = record.get("oos_viol_probs")
    n_rec = record["n_rec"]
    if any(
        not isinstance(values, list) or len(values) != n_rec
        for values in (risks, record.get("recommended_x"), record.get("oos_f12"))
    ):
        raise ValueError(f"Per-design OOS length mismatch: {where}")
    if any(not math.isfinite(value) or not 0 <= value <= 1 for value in risks):
        raise ValueError(f"Invalid per-design OOS risk: {where}")
    for suffix, threshold in (("strict", 0.05 + 1e-9), ("tol", 0.065)):
        if record[f"n_feas_{suffix}"] != sum(value <= threshold for value in risks):
            raise ValueError(f"OOS feasible count differs from per-design risks: {where}")
    if n_rec and (
        abs(record["oos_mean_viol"] - sum(risks) / n_rec) > 1e-6
        or abs(record["oos_max_viol"] - max(risks)) > 1e-6
    ):
        raise ValueError(f"OOS risk summary differs from per-design risks: {where}")


def load_fresh(data: dict, shards_dir: Path):
    records, markers = {}, []
    if not shards_dir.is_dir():
        raise ValueError(f"Missing wave shards directory: {shards_dir}")
    jsonl_paths = sorted(shards_dir.glob("*.jsonl"))
    done_stems = {p.name.removesuffix(".done.json") for p in shards_dir.glob("*.done.json")}
    if {p.stem for p in jsonl_paths} != done_stems:
        raise ValueError(
            f"Shard result/completion marker mismatch in {shards_dir}: "
            f"{len(jsonl_paths)} jsonl vs {len(done_stems)} done.json"
        )
    for path in jsonl_paths:
        marker = json.loads(path.with_suffix(".done.json").read_text(encoding="utf-8"))
        start, end = marker["start"], marker["end"]
        if not 0 <= start < end <= len(data["items"]):
            raise ValueError(f"Invalid completed slice: {path}")
        items = data["items"][start:end]
        expected = {it["item_key"]: it for it in items}
        if (
            marker.get("wave") != data["wave"]
            or marker.get("shard_tag") != path.stem
            or marker.get("expected_items") != items
        ):
            raise ValueError(f"Completion marker identity mismatch: {path}")
        shard = {}
        for record, where in previous._jsonl_records(path):
            key = record.get("_item_key")
            if key not in expected or key in records or key in shard:
                raise ValueError(f"Unexpected or duplicate shard item: {where}, {key}")
            validate_record(record, expected[key], where)
            if record.get("_host") != marker.get("host"):
                raise ValueError(f"Completion host differs from record: {where}")
            shard[key] = record
        if set(shard) != set(expected):
            raise ValueError(f"Incomplete shard: {path}")
        checks = {
            "expected_count": len(items),
            "actual_count": len(shard),
            "actual_item_keys": sorted(shard),
            "expected_optimization_evals": sum(it["budget"] for it in items),
            "actual_optimization_evals": sum(r["total_evals"] for r in shard.values()),
            "actual_oos_evals": sum(r.get("oos_evals", 0) for r in shard.values()),
            "actual_physical_evals": sum(r["total_evals"] + r.get("oos_evals", 0) for r in shard.values()),
        }
        if any(marker.get(field) != value for field, value in checks.items()):
            raise ValueError(f"Completion marker count/cost mismatch: {path}")
        for record in shard.values():
            record["record_origin"] = "fresh_or_v6"
        records.update(shard)
        markers.append(
            {
                "shard_tag": path.stem,
                "start": start,
                "end": end,
                "host": marker["host"],
                "actual_count": len(shard),
            }
        )
    if set(records) != {it["item_key"] for it in data["items"]}:
        missing = sorted({it["item_key"] for it in data["items"]} - set(records))
        raise ValueError(f"Incomplete wave {data['wave']}: missing {len(missing)} items; first={missing[0]}")
    return records, markers


def collect(manifest_dir: Path, shards_root: Path, source_manifest_dir: Path):
    canonical, scope = build_all(source_manifest_dir)
    records, expected, derived, wave_status = {}, {}, [], {}
    for wave in WAVES:
        data = json.loads((manifest_dir / f"{wave}.json").read_text(encoding="utf-8"))
        if data != canonical[wave]:
            raise ValueError(f"Frozen OR-v6 manifest differs from canonical identities: {wave}")
        if data.get("reused_items"):
            raise ValueError(f"OR-v6 forbids reused_items, found {len(data['reused_items'])} in {wave}")
        entries = data["items"] + data["derived_items"]
        expected.update({it["item_key"]: it for it in entries})
        fresh, markers = load_fresh(data, shards_root / wave)
        records.update(fresh)
        derived.extend(data["derived_items"])
        wave_status[wave] = {
            "expected_fresh": len(data["items"]),
            "verified_fresh": len(fresh),
            "reused": 0,
            "derived": len(data["derived_items"]),
            "total_records": len(entries),
            "shard_count": len(markers),
            "completion_markers": markers,
        }
    for item in derived:
        record = previous._derive_ablation(item, records[item["source_item_key"]])
        validate_record(record, item, item["item_key"])
        records[item["item_key"]] = record
    if set(records) != set(expected) or len(records) != 7160:
        raise ValueError(f"Full 7,160-record coverage mismatch: got {len(records)}")
    summary = {
        "revision": "or_v6_20261126",
        "expected_count": 7160,
        "actual_count": len(records),
        "distinct_20seed_cells": 358,
        "unresolved": 0,
        "sources": {
            "manifest_dir": str(manifest_dir),
            "shards_root": str(shards_root),
            "reused_records": 0,
        },
        "scope": scope,
        "waves": wave_status,
        "corrupt_records": 0,
        "orphan_records": 0,
        "conflicting_duplicates": 0,
        "cross_table_identity": previous._cross_table_identity(records, 160),
        "response_costs": {
            "fresh_or_v6": {
                "optimization_evals": sum(
                    r["total_evals"] for r in records.values() if r["record_origin"] == "fresh_or_v6"
                ),
                "oos_evals": sum(
                    r.get("oos_evals", 0) for r in records.values() if r["record_origin"] == "fresh_or_v6"
                ),
                "physical_total_evals": sum(
                    r["total_evals"] + r.get("oos_evals", 0)
                    for r in records.values()
                    if r["record_origin"] == "fresh_or_v6"
                ),
            }
        },
        "derived_rows_add_simulation_cost": 0,
    }
    return records, summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("manifest-dir", "shards-root", "out-root"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument(
        "--source-manifest-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "manifests/or_v3_20261123",
    )
    args = parser.parse_args()
    records, summary = collect(args.manifest_dir, args.shards_root, args.source_manifest_dir)
    outputs = {
        "phase4": (ARCHIVE_FILES["phase4"], previous.summarize_p4),
        "microgrid24": (ARCHIVE_FILES["microgrid24"], previous.summarize_mg),
        "ed24": (ARCHIVE_FILES["ed24"], previous.summarize_ed),
        "ablation": (ARCHIVE_FILES["ablation"], previous.summarize_abl),
    }
    summary["outputs"] = {}
    for task, (relative, summarize) in outputs.items():
        subset = [r for r in records.values() if r["_task_type"] == task]
        path = args.out_root / relative
        previous._write_clean_jsonl(path, subset)
        summarize(path, path.parent)
        summary["outputs"][task] = {"count": len(subset), "file": relative.as_posix()}
    gamma = [r for r in records.values() if r["_task_type"] == "ed24_gamma"]
    ed = [r for r in records.values() if r["_task_type"] == "ed24"]
    gamma_path = args.out_root / "results_ed24_v23_20seeds/ed24_gamma_sweep.jsonl"
    previous._write_clean_jsonl(gamma_path, gamma)
    previous._summarize_ed_gamma(gamma, ed, gamma_path.parent)
    summary["outputs"]["ed24_gamma"] = {"count": len(gamma)}
    summary["status"] = "complete"
    (args.out_root / "MERGE_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(f"Merged 7160 records: 7000 OR-v6 fresh, 0 reused, 160 derived -> {args.out_root}")


if __name__ == "__main__":
    main()
