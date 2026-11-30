"""Zero-conflict server-side merger, strict validator & forensic auditor for OR-v10.

Reconciles exactly 7,160 records:
  - 2,680 fresh OR-v10 S-HetMOO-family runs from isolated OR-v10 shard outputs (record_origin='fresh_or_v10')
  - 4,320 retained untouched external-baseline runs from verified OR-v6 merged archive (record_origin='retained_or_v6')
  - 160 deterministic exact-alias derived ablation records re-derived from fresh OR-v10 runs
    (record_origin='derived_from_or_v10')
Also summarizes compact zero-leakage iterative HV/GD/IGD/CVR trajectories via the updated summarizers.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Dict

from cluster import verify_and_merge_or_v3 as previous
from cluster.or_v10_20261130.build_or_v10_manifests import WAVES, build_all

ARCHIVE_FILES = {
    **previous.ARCHIVE_FILES,
    "ablation": Path("results_ablations_sensitivity_20seeds/ablations_sensitivity_runs.jsonl"),
}


def validate_record(record: dict, item: dict, where: str, archived: bool = False) -> None:
    previous._validate_record(record, item, where, archived=archived)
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
            record["record_origin"] = "fresh_or_v10"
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


def load_retained_or_v6(or_v6_merged_root: Path) -> Dict[str, dict]:
    index: Dict[str, dict] = {}
    files_to_read = [
        or_v6_merged_root / ARCHIVE_FILES["phase4"],
        or_v6_merged_root / ARCHIVE_FILES["ed24"],
        or_v6_merged_root / ARCHIVE_FILES["microgrid24"],
        or_v6_merged_root / ARCHIVE_FILES["ablation"],
        or_v6_merged_root / "results_ed24_v23_20seeds/ed24_gamma_sweep.jsonl",
    ]
    for path in files_to_read:
        if not path.is_file():
            raise ValueError(f"Missing OR-v6 merged archive file: {path}")
        for record, where in previous._jsonl_records(path):
            key = record.get("_item_key")
            if not key:
                raise ValueError(f"Missing _item_key in OR-v6 archive: {where}")
            if key in index:
                raise ValueError(f"Duplicate _item_key in OR-v6 archive: {key}")
            index[key] = record
    return index


def collect(
    manifest_dir: Path,
    shards_root: Path,
    or_v6_merged_root: Path,
    source_manifest_dir: Path,
):
    canonical, scope = build_all(source_manifest_dir)
    or_v6_index = load_retained_or_v6(or_v6_merged_root)

    records, expected, derived, wave_status = {}, {}, [], {}
    for wave in WAVES:
        data = json.loads((manifest_dir / f"{wave}.json").read_text(encoding="utf-8"))
        if data != canonical[wave]:
            raise ValueError(f"Frozen OR-v10 manifest differs from canonical identities: {wave}")
        entries = data["items"] + data["reused_items"] + data["derived_items"]
        expected.update({it["item_key"]: it for it in entries})

        fresh, markers = load_fresh(data, shards_root / wave)
        for k in fresh:
            if k in records:
                raise ValueError(f"Duplicate key across waves (fresh): {k}")
        records.update(fresh)

        reused_loaded = 0
        for item in data["reused_items"]:
            key = item["item_key"]
            if key in records:
                raise ValueError(f"Overlap between fresh OR-v10 and retained OR-v6 key: {key}")
            if key not in or_v6_index:
                raise ValueError(f"Missing retained OR-v6 record in {or_v6_merged_root}: {key}")
            rec = dict(or_v6_index[key])
            validate_record(rec, item, f"retained_or_v6:{key}", archived=True)
            rec["record_origin"] = "retained_or_v6"
            records[key] = rec
            reused_loaded += 1

        derived.extend(data["derived_items"])
        wave_status[wave] = {
            "expected_fresh": len(data["items"]),
            "verified_fresh": len(fresh),
            "expected_reused": len(data["reused_items"]),
            "verified_reused": reused_loaded,
            "derived": len(data["derived_items"]),
            "total_records": len(entries),
            "shard_count": len(markers),
        }

    for item in derived:
        src = records[item["source_item_key"]]
        if src.get("record_origin") != "fresh_or_v10":
            raise ValueError(f"Derived source is not fresh_or_v10: {item['source_item_key']}")
        record = previous._derive_ablation(item, src)
        record["record_origin"] = "derived_from_or_v10"
        validate_record(record, item, item["item_key"])
        records[item["item_key"]] = record

    if set(records) != set(expected) or len(records) != 7160:
        raise ValueError(f"Full 7,160-record coverage mismatch: got {len(records)}")

    def _cost_block(origin_set):
        sub = [r for r in records.values() if r.get("record_origin") in origin_set]
        opt_e = sum(int(r["total_evals"]) for r in sub)
        oos_e = sum(int(r.get("oos_evals", 0)) for r in sub)
        return {
            "record_count": len(sub),
            "optimization_evals": opt_e,
            "oos_evals": oos_e,
            "physical_total_evals": opt_e + oos_e,
        }

    fresh_cost = _cost_block({"fresh_or_v10"})
    reused_cost = _cost_block({"retained_or_v6"})
    canon_cost = _cost_block({"fresh_or_v10", "retained_or_v6"})

    summary = {
        "revision": "or_v10_20261130",
        "status": "complete",
        "expected_count": 7160,
        "actual_count": len(records),
        "unresolved": 0,
        "sources": {
            "fresh_records": fresh_cost["record_count"],
            "reused_external_records": reused_cost["record_count"],
            "derived_records": 160,
        },
        "waves": wave_status,
        "response_costs": {
            "fresh_or_v10": fresh_cost,
            "retained_external_or_v6": reused_cost,
            "canonical_7160_matrix": canon_cost,
        },
    }
    return records, summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest-dir", type=Path, required=True)
    parser.add_argument("--shards-root", type=Path, required=True)
    parser.add_argument("--or-v6-merged-root", type=Path, required=True)
    parser.add_argument("--out-root", type=Path, required=True)
    parser.add_argument(
        "--source-manifest-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "or_v6_20261126/manifests",
    )
    args = parser.parse_args()
    records, summary = collect(
        args.manifest_dir, args.shards_root, args.or_v6_merged_root, args.source_manifest_dir
    )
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
    summary["outputs"]["ed24_gamma"] = {
        "count": len(gamma),
        "file": "results_ed24_v23_20seeds/ed24_gamma_sweep.jsonl",
    }

    (args.out_root / "MERGE_SUMMARY.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
