"""Zero-conflict server-side merger, strict validator & deep forensic auditor for OR-v7.

Reconciles exactly 7,160 records:
  - 1,920 fresh OR-v7 runs from isolated OR-v7 shard outputs (record_origin='fresh_or_v7')
  - 5,080 retained unaffected OR-v6 runs from verified OR-v6 merged archive (record_origin='retained_or_v6')
  - 160 deterministic exact-alias derived ablation records re-derived from fresh OR-v7 runs
    (record_origin='derived_from_or_v7')

Also emits:
  - MERGE_SUMMARY.json (with explicit unresolved=0, sources.reused_records=5080, 3-layer cost ledger)
  - SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json (single-run max hv_ratio across all 5,400 synthetic runs,
    BoTorch qlog_attempts/qlog_fallbacks exact archive audit, and OR-v7 vs OR-v6 Stage-3 diff summary)
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

from cluster import verify_and_merge_or_v3 as previous
from cluster.or_v7_20261127.build_or_v7_manifests import WAVES, build_all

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
            record["record_origin"] = "fresh_or_v7"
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
    """Load all real non-derived OR-v6 records keyed by _item_key for verified retention and diffing."""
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


def build_forensic_audits(records: Dict[str, dict], or_v6_index: Dict[str, dict]) -> dict:
    # 1. Single-run max hv_ratio across all 5,400 synthetic runs
    by_prob = defaultdict(list)
    for r in records.values():
        if r.get("_task_type") == "phase4":
            by_prob[r["problem"]].append(r)

    synth_hv_audit = {}
    global_max_ratio = -1.0
    global_max_info = None
    for prob in sorted(by_prob):
        recs = by_prob[prob]
        ratios = [float(r["hv_ratio"]) for r in recs]
        max_idx = max(range(len(recs)), key=lambda i: ratios[i])
        max_r = recs[max_idx]
        gt1 = [r for r in recs if float(r["hv_ratio"]) > 1.0]
        gt1_eps = [r for r in recs if float(r["hv_ratio"]) > 1.0 + 1e-6]
        if ratios[max_idx] > global_max_ratio:
            global_max_ratio = ratios[max_idx]
            global_max_info = {
                "problem": prob,
                "method": max_r["method"],
                "budget": int(max_r["budget"]),
                "seed": int(max_r["seed"]),
                "hv_ratio": float(max_r["hv_ratio"]),
                "true_hv": float(max_r.get("true_hv", 0.0)),
                "achieved_hv": float(max_r.get("hv", 0.0)),
            }
        synth_hv_audit[prob] = {
            "n_runs": len(recs),
            "max_hv_ratio": float(max_r["hv_ratio"]),
            "max_method": max_r["method"],
            "max_budget": int(max_r["budget"]),
            "max_seed": int(max_r["seed"]),
            "count_gt_1_0": len(gt1),
            "count_gt_1_0_plus_1e6": len(gt1_eps),
        }

    # 2. BoTorch-qLogNEHVI exact extra/fallback audit across all 720 runs
    bt_runs = [r for r in records.values() if r.get("method") == "BoTorch-qLogNEHVI"]
    bt_extra_keys = sorted({k for r in bt_runs for k in (r.get("extra") or {}).keys()})
    bt_by_task = {}
    tot_att = 0.0
    tot_fb = 0.0
    for tt in ("phase4", "ed24", "microgrid24"):
        sub = [r for r in bt_runs if r.get("_task_type") == tt]
        att = sum(float((r.get("extra") or {}).get("qlog_attempts", 0.0)) for r in sub)
        fb = sum(float((r.get("extra") or {}).get("qlog_fallbacks", 0.0)) for r in sub)
        tot_att += att
        tot_fb += fb
        bt_by_task[tt] = {
            "n_runs": len(sub),
            "qlog_attempts_total": int(round(att)),
            "qlog_fallbacks_total": int(round(fb)),
            "fallback_rate": (fb / att) if att > 0 else 0.0,
            "runs_with_any_fallback": sum(
                1 for r in sub if float((r.get("extra") or {}).get("qlog_fallbacks", 0.0)) > 0
            ),
        }

    # 3. Direct OR-v7 vs OR-v6 Stage-3 diff summary on the 1,920 fresh runs
    fresh_keys = [k for k, r in records.items() if r.get("record_origin") == "fresh_or_v7"]
    n_changed_nrec = 0
    n_changed_hv = 0
    max_abs_dhv = 0.0
    by_tt_diff = defaultdict(lambda: {"count": 0, "n_rec_changed": 0, "hv_changed": 0, "sum_nrec_v6": 0.0, "sum_nrec_v7": 0.0})
    for k in fresh_keys:
        r7 = records[k]
        r6 = or_v6_index.get(k)
        if r6 is None:
            continue
        tt = r7["_task_type"]
        d = by_tt_diff[tt]
        d["count"] += 1
        d["sum_nrec_v6"] += float(r6.get("n_rec", 0))
        d["sum_nrec_v7"] += float(r7.get("n_rec", 0))
        if int(r6.get("n_rec", -1)) != int(r7.get("n_rec", -2)):
            n_changed_nrec += 1
            d["n_rec_changed"] += 1
        hv_key = "hv_ratio" if tt in ("phase4", "ablation") else "oos_hv_strict"
        if hv_key in r6 and hv_key in r7:
            diff_hv = abs(float(r7[hv_key]) - float(r6[hv_key]))
            if diff_hv > 1e-12:
                n_changed_hv += 1
                d["hv_changed"] += 1
            if diff_hv > max_abs_dhv:
                max_abs_dhv = diff_hv

    return {
        "synthetic_single_run_hv_ratio": {
            "total_synthetic_runs": sum(len(v) for v in by_prob.values()),
            "global_max": global_max_info,
            "per_problem": synth_hv_audit,
        },
        "botorch_qlognehvi_audit": {
            "total_runs": len(bt_runs),
            "observed_extra_keys": bt_extra_keys,
            "total_qlog_attempts": int(round(tot_att)),
            "total_qlog_fallbacks": int(round(tot_fb)),
            "overall_fallback_rate": (tot_fb / tot_att) if tot_att > 0 else 0.0,
            "by_task_type": bt_by_task,
        },
        "or_v7_vs_or_v6_stage3_rerun_diff": {
            "fresh_or_v7_count": len(fresh_keys),
            "n_rec_changed_runs": n_changed_nrec,
            "hv_metric_changed_runs": n_changed_hv,
            "max_abs_hv_diff": max_abs_dhv,
            "by_task_type": {
                tt: {
                    **vals,
                    "mean_nrec_v6": vals["sum_nrec_v6"] / max(vals["count"], 1),
                    "mean_nrec_v7": vals["sum_nrec_v7"] / max(vals["count"], 1),
                }
                for tt, vals in sorted(by_tt_diff.items())
            },
        },
    }


def collect(
    manifest_dir: Path,
    shards_root: Path,
    or_v6_merged_root: Path,
    source_manifest_dir: Path,
):
    canonical, scope = build_all(source_manifest_dir)
    or_v6_index = load_retained_or_v6(or_v6_merged_root)
    or_v6_summary = json.loads((or_v6_merged_root / "MERGE_SUMMARY.json").read_text(encoding="utf-8"))

    records, expected, derived, wave_status = {}, {}, [], {}
    for wave in WAVES:
        data = json.loads((manifest_dir / f"{wave}.json").read_text(encoding="utf-8"))
        if data != canonical[wave]:
            raise ValueError(f"Frozen OR-v7 manifest differs from canonical identities: {wave}")
        entries = data["items"] + data["reused_items"] + data["derived_items"]
        expected.update({it["item_key"]: it for it in entries})

        # 1) Load fresh OR-v7 shards
        fresh, markers = load_fresh(data, shards_root / wave)
        for k in fresh:
            if k in records:
                raise ValueError(f"Duplicate key across waves (fresh): {k}")
        records.update(fresh)

        # 2) Load & strictly validate retained unaffected OR-v6 items
        reused_loaded = 0
        for item in data["reused_items"]:
            key = item["item_key"]
            if key in records:
                raise ValueError(f"Overlap between fresh OR-v7 and retained OR-v6 key: {key}")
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
            "completion_markers": markers,
        }

    # 3) Re-derive all 160 exact-alias ablation rows strictly from fresh OR-v7 records
    for item in derived:
        src = records[item["source_item_key"]]
        if src.get("record_origin") != "fresh_or_v7":
            raise ValueError(f"Derived source is not fresh_or_v7: {item['source_item_key']}")
        record = previous._derive_ablation(item, src)
        record["record_origin"] = "derived_from_or_v7"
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

    fresh_cost = _cost_block({"fresh_or_v7"})
    reused_cost = _cost_block({"retained_or_v6"})
    canon_cost = _cost_block({"fresh_or_v7", "retained_or_v6"})
    or_v6_phys = int(or_v6_summary["response_costs"]["fresh_or_v6"]["physical_total_evals"])

    forensic = build_forensic_audits(records, or_v6_index)

    summary = {
        "revision": "or_v7_20261127",
        "status": "complete",
        "expected_count": 7160,
        "actual_count": len(records),
        "distinct_20seed_cells": 358,
        "unresolved": 0,
        "sources": {
            "manifest_dir": str(manifest_dir),
            "shards_root": str(shards_root),
            "retained_or_v6_root": str(or_v6_merged_root),
            "fresh_records": fresh_cost["record_count"],
            "reused_records": reused_cost["record_count"],
            "derived_records": 160,
        },
        "scope": scope,
        "waves": wave_status,
        "corrupt_records": 0,
        "orphan_records": 0,
        "conflicting_duplicates": 0,
        "cross_table_identity": previous._cross_table_identity(records, 160),
        "response_costs": {
            "layer1_or_v7_incremental_fresh": fresh_cost,
            "layer2_retained_unaffected_or_v6": reused_cost,
            "layer2_canonical_7160_matrix": {
                **canon_cost,
                "derived_records": 160,
                "total_records_with_derived": 7160,
            },
            "layer3_cumulative_or_v6_plus_or_v7_incremental": {
                "or_v6_full_fresh_physical_evals": or_v6_phys,
                "or_v7_incremental_physical_evals": fresh_cost["physical_total_evals"],
                "combined_or_v6_and_or_v7_physical_evals": or_v6_phys + fresh_cost["physical_total_evals"],
            },
        },
        "derived_rows_add_simulation_cost": 0,
    }
    return records, summary, forensic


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
    records, summary, forensic = collect(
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
    (args.out_root / "SINGLE_RUN_HV_AND_BOTORCH_AUDIT.json").write_text(
        json.dumps(forensic, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "revision": summary["revision"],
                "actual_count": summary["actual_count"],
                "unresolved": summary["unresolved"],
                "sources": summary["sources"],
                "response_costs": summary["response_costs"],
                "global_max_hv_ratio": forensic["synthetic_single_run_hv_ratio"]["global_max"],
                "botorch_fallbacks": forensic["botorch_qlognehvi_audit"]["total_qlog_fallbacks"],
                "botorch_attempts": forensic["botorch_qlognehvi_audit"]["total_qlog_attempts"],
                "stage3_diff": {
                    k: v
                    for k, v in forensic["or_v7_vs_or_v6_stage3_rerun_diff"].items()
                    if k != "by_task_type"
                },
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
