"""Validate complete revision records before analysis on a jump server.

Manifests distinguish reruns, unchanged archived comparisons, and ablation rows
derived from identical Phase 4 runs. Original result files remain unchanged.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from engineering_cases.run_ed24_full import summarize_jsonl as summarize_ed
from engineering_cases.run_microgrid24_full import summarize_jsonl as summarize_mg
from experiments.run_ablations_sensitivity import summarize as summarize_abl
from experiments.run_phase4_main import summarize_jsonl as summarize_p4

BASELINE_COMMIT = "18e9e2eb774f79753e860dd80ac0a1f3d8ce641e"
DEFAULT_WAVES = ["wave1_eng_and_abl", "wave2_synth_n300_n500", "wave3_synth_n800"]
ARCHIVE_FILES = {
    "phase4": Path("experiments/results_phase4_20seeds/phase4_runs.jsonl"),
    "microgrid24": Path("engineering_cases/results_microgrid24_caiso2024_20seeds/microgrid24_runs.jsonl"),
    "ed24": Path("engineering_cases/results_ed24_v23_20seeds/ed24_runs.jsonl"),
}
EQUIVALENT_VARIANTS = {
    "Default (r0=3, 19/69/12, g=0.72)": "S-HetMOO",
    "Full S-HetMOO (v2.3)": "S-HetMOO",
    "NoHet (Pooled-S-MOO)": "Pooled-S-MOO",
}


def _jsonl_records(path):
    with path.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Corrupt JSON at {path}:{line_no}") from exc
            if not isinstance(record, dict):
                raise ValueError(f"Non-object record at {path}:{line_no}")
            yield record, f"{path}:{line_no}"


def _integer(record, field, where):
    value = record.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"Missing/non-integer {field} at {where}: {value!r}")
    return value


def _number(record, field, where, lower=0.0, upper=None):
    value = record.get(field)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"Missing/non-finite {field} at {where}: {value!r}")
    if value < lower or (upper is not None and value > upper):
        raise ValueError(f"Out-of-range {field} at {where}: {value}")
    return float(value)


def _validate_record(record, item, where, archived=False):
    for field, expected in (("_item_key", item["item_key"]), ("_task_type", item["task_type"])):
        if record.get(field) != expected:
            raise ValueError(f"Identity mismatch for {field} at {where}")
    expected_idx = item["original_manifest_idx"] if archived else item["idx"]
    if _integer(record, "_manifest_idx", where) != expected_idx:
        raise ValueError(f"Manifest index mismatch at {where}")
    for field in ("problem", "method", "suite", "variant", "seed", "budget", "n_oos", "gamma"):
        if field in item and record.get(field) != item[field]:
            raise ValueError(f"Identity mismatch for {field} at {where}")
    if _integer(record, "total_evals", where) != item["budget"]:
        raise ValueError(f"Actual budget mismatch at {where}")
    n_rec = _integer(record, "n_rec", where)
    if n_rec < 0:
        raise ValueError(f"Negative recommendation count at {where}")
    task_type = item["task_type"]
    if task_type in ("phase4", "ablation"):
        n_feas = _integer(record, "n_feas", where)
        if not 0 <= n_feas <= n_rec:
            raise ValueError(f"Feasible count mismatch at {where}")
        cvr = _number(record, "cvr", where, upper=1.0)
        if abs(cvr - (1.0 - n_feas / n_rec if n_rec else 1.0)) > 1e-6:
            raise ValueError(f"CVR/count mismatch at {where}")
        _number(record, "hv_ratio", where)
        _number(record, "logvar3_rmse", where)
        igd_field = "igd_feas" if task_type == "phase4" else "igd"
        if n_feas:
            _number(record, igd_field, where)
        elif record.get(igd_field) is not None or record["hv_ratio"] != 0:
            raise ValueError(f"Nonzero quality for empty feasible set at {where}")
        if n_rec or record.get("max_viol") is not None:
            _number(record, "max_viol", where)
        if task_type == "phase4":
            for field in ("hv_feas", "true_hv", "wall_time_sec"):
                _number(record, field, where)
        else:
            for field in ("calibrated_q", "shrinkage_rho3", "wall_sec"):
                _number(record, field, where)
    elif task_type in ("ed24", "microgrid24", "ed24_gamma"):
        for suffix in ("strict", "tol"):
            n_feas = _integer(record, f"n_feas_{suffix}", where)
            if not 0 <= n_feas <= n_rec:
                raise ValueError(f"Feasible count mismatch at {where}")
            cvr = _number(record, f"oos_cvr_{suffix}", where, upper=1.0)
            if n_rec and abs(cvr - (1.0 - n_feas / n_rec)) > 1e-6:
                raise ValueError(f"OOS CVR/count mismatch at {where}")
            _number(record, f"oos_hv_{suffix}", where)
        for field in ("oos_mean_viol", "oos_max_viol"):
            _number(record, field, where, upper=1.0)
        _number(record, "wall_sec" if task_type == "ed24_gamma" else "wall_time_sec", where)
        if not archived:
            n_oos = _integer(record, "n_oos", where)
            if _integer(record, "oos_evals", where) != n_oos * n_rec:
                raise ValueError(f"OOS evaluation cost mismatch at {where}")
            if _integer(record, "total_physical_evals", where) != record["total_evals"] + record["oos_evals"]:
                raise ValueError(f"Total physical evaluation cost mismatch at {where}")
            risks = record.get("oos_viol_probs")
            if any(not isinstance(v, list) or len(v) != n_rec for v in
                   (risks, record.get("recommended_x"), record.get("oos_f12"))):
                raise ValueError(f"Per-design OOS length mismatch at {where}")
            if any(not math.isfinite(v) or not 0 <= v <= 1 for v in risks):
                raise ValueError(f"Invalid per-design risk at {where}")
            if record["n_feas_strict"] != sum(v <= 0.05 for v in risks):
                raise ValueError(f"Strict feasible count differs from OOS risks at {where}")
            if record["n_feas_tol"] != sum(v <= 0.065 for v in risks):
                raise ValueError(f"Tolerance feasible count differs from OOS risks at {where}")
            if n_rec and (abs(record["oos_mean_viol"] - sum(risks) / n_rec) > 1e-6
                          or abs(record["oos_max_viol"] - max(risks)) > 1e-6):
                raise ValueError(f"OOS risk summary mismatch at {where}")
    else:
        raise ValueError(f"Unknown task type {task_type!r} at {where}")


def _load_manifest(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data["items"] + data.get("reused_items", []) + data.get("derived_items", [])
    if data["total_items"] != len(data["items"]) or data.get("total_records", len(items)) != len(items):
        raise ValueError(f"Manifest count mismatch at {path}")
    if len({it["item_key"] for it in items}) != len(items):
        raise ValueError(f"Duplicate manifest item key at {path}")
    if sorted(it["idx"] for it in items) != list(range(len(items))):
        raise ValueError(f"Manifest indices are not one-to-one at {path}")
    if data.get("reused_items") and data.get("baseline_commit") != BASELINE_COMMIT:
        raise ValueError(f"Unexpected baseline commit at {path}")
    return data


def _load_and_verify_wave(manifest_path, shards_dir):
    data = _load_manifest(manifest_path)
    expected = {it["item_key"]: it for it in data["items"]}
    if not shards_dir.is_dir():
        raise ValueError(f"Missing wave directory: {shards_dir}")
    records, origins, duplicates = {}, {}, 0
    for path in sorted(shards_dir.glob("*.jsonl")):
        for record, where in _jsonl_records(path):
            key = record.get("_item_key")
            if key not in expected:
                raise ValueError(f"Unexpected orphan item {key!r} at {where}")
            _validate_record(record, expected[key], where)
            if key in records:
                if record != records[key]:
                    raise ValueError(f"Conflicting duplicate {key!r}: {origins[key]} and {where}")
                duplicates += 1
            else:
                records[key], origins[key] = record, where
    missing = sorted(set(expected) - set(records))
    if missing:
        raise ValueError(f"Wave {data['wave']} incomplete: {len(missing)} missing items; first={missing[0]}")
    return records, {"expected_reruns": len(expected), "verified_reruns": len(records), "exact_duplicates": duplicates}


def _load_reused_records(items, baseline_root):
    wanted, records = {it["item_key"]: it for it in items}, {}
    for task_type in sorted({it["task_type"] for it in items}):
        if task_type not in ("phase4", "microgrid24"):
            raise ValueError(f"Reuse is not authorized for task type {task_type}")
        for record, where in _jsonl_records(baseline_root / ARCHIVE_FILES[task_type]):
            key = record.get("_item_key")
            if key not in wanted:
                continue
            item = wanted[key]
            if item["method"] not in ("Tan-GPR-KG-Fixed", "hetGP-cParEGO"):
                raise ValueError(f"Affected method cannot be reused: {key}")
            if key in records:
                raise ValueError(f"Duplicate archived reuse record {key} at {where}")
            _validate_record(record, item, where, archived=True)
            reused = dict(record)
            reused.update({"_source_manifest_idx": record["_manifest_idx"], "_manifest_idx": item["idx"],
                           "source_commit": BASELINE_COMMIT, "record_origin": "reused_unchanged"})
            if task_type == "microgrid24":
                reused["oos_evals"] = record["n_oos"] * record["n_rec"]
                reused["total_physical_evals"] = record["total_evals"] + reused["oos_evals"]
                reused["oos_cost_source"] = "archived n_oos times evaluated recommendation count"
            records[key] = reused
    missing = sorted(set(wanted) - set(records))
    if missing:
        raise ValueError(f"Missing archived reuse records: {len(missing)}; first={missing[0]}")
    return records


def _derive_ablation(item, source):
    equivalent = EQUIVALENT_VARIANTS.get(item["variant"])
    if item["task_type"] != "ablation" or source["_task_type"] != "phase4" or source["method"] != equivalent:
        raise ValueError(f"Invalid derived ablation source for {item['item_key']}")
    expected_overrides = {"use_heteroscedastic": False} if equivalent == "Pooled-S-MOO" else {}
    if item.get("overrides") != expected_overrides:
        raise ValueError(f"Derived ablation settings differ from Phase 4 for {item['item_key']}")
    for field in ("problem", "budget", "seed"):
        if item[field] != source[field]:
            raise ValueError(f"Derived ablation {field} mismatch for {item['item_key']}")
    return {
        **{f: item[f] for f in ("suite", "problem", "variant", "budget", "seed")},
        **{f: source[f] for f in ("total_evals", "n_rec", "n_feas", "hv_ratio", "cvr", "max_viol", "logvar3_rmse")},
        "igd": source["igd_feas"], "calibrated_q": source["extra"]["calibrated_q"],
        "shrinkage_rho3": source["extra"]["rho3"], "wall_sec": source["wall_time_sec"],
        "_item_key": item["item_key"], "_task_type": "ablation", "_manifest_idx": item["idx"],
        "source_item_key": item["source_item_key"], "record_origin": "derived_identical_run",
    }


def _cross_table_identity(records, expected_pairs):
    phase4 = {(r["problem"], r["budget"], r["method"], r["seed"]): r
              for r in records.values() if r["_task_type"] == "phase4"}
    compared = 0
    fields = ("hv_ratio", "cvr", "n_rec", "n_feas", "max_viol", "logvar3_rmse")
    for record in records.values():
        if record["_task_type"] != "ablation" or record["variant"] not in EQUIVALENT_VARIANTS:
            continue
        identity = (record["problem"], record["budget"], EQUIVALENT_VARIANTS[record["variant"]], record["seed"])
        if identity not in phase4:
            raise ValueError(f"Missing Phase 4 cross-table counterpart: {identity}")
        counterpart = phase4[identity]
        pairs = [(f, record[f], counterpart[f]) for f in fields] + [("igd", record["igd"], counterpart["igd_feas"])]
        for field, left, right in pairs:
            if left is None or right is None:
                equal = left is None and right is None
            else:
                equal = abs(left - right) <= (0 if field in ("n_rec", "n_feas") else 1e-6)
            if not equal:
                raise ValueError(f"Cross-table mismatch {identity}, {field}: {left} vs {right}")
        compared += 1
    if compared != expected_pairs:
        raise ValueError(f"Cross-table pair count {compared} != expected {expected_pairs}")
    return {"pairs_checked": compared, "fields": list(fields) + ["igd"], "absolute_tolerance": 1e-6, "mismatches": 0}


def collect_complete_records(manifest_dir, shards_root, baseline_root, waves=DEFAULT_WAVES):
    """No statistical summaries are produced until this function succeeds."""
    records, expected, wave_status, derived = {}, {}, {}, []
    for wave in waves:
        manifest_path = manifest_dir / f"{wave}.json"
        data = _load_manifest(manifest_path)
        if data["wave"] != wave:
            raise ValueError(f"Wave identity mismatch at {manifest_path}")
        entries = data["items"] + data.get("reused_items", []) + data.get("derived_items", [])
        for item in entries:
            if item["item_key"] in expected:
                raise ValueError(f"Cross-wave key collision: {item['item_key']}")
            expected[item["item_key"]] = item
        reruns, status = _load_and_verify_wave(manifest_path, shards_root / wave)
        for record in reruns.values():
            record["record_origin"] = "rerun"
        reused = _load_reused_records(data.get("reused_items", []), baseline_root)
        records.update(reruns)
        records.update(reused)
        derived.extend(data.get("derived_items", []))
        status.update({"reused": len(reused), "derived": len(data.get("derived_items", [])), "total_records": len(entries)})
        wave_status[wave] = status
    for item in derived:
        source = records.get(item["source_item_key"])
        if source is None:
            raise ValueError(f"Missing derived source {item['source_item_key']}")
        record = _derive_ablation(item, source)
        _validate_record(record, item, item["item_key"])
        records[item["item_key"]] = record
    if set(records) != set(expected):
        raise ValueError("Global manifest coverage mismatch")
    cross_table = _cross_table_identity(records, len(derived))
    summary = {
        "expected_count": len(expected), "actual_count": len(records), "unresolved": 0,
        "sources": {"baseline_commit": BASELINE_COMMIT, "baseline_root": str(baseline_root),
                    "manifest_dir": str(manifest_dir), "shards_root": str(shards_root)},
        "waves": wave_status, "corrupt_records": 0, "orphan_records": 0, "conflicting_duplicates": 0,
        "cross_table_identity": cross_table,
        "response_costs": {
            origin: {"optimization_evals": sum(r["total_evals"] for r in records.values() if r["record_origin"] == origin),
                     "oos_evals": sum(r.get("oos_evals", 0) for r in records.values() if r["record_origin"] == origin)}
            for origin in ("rerun", "reused_unchanged")
        }, "derived_rows_add_simulation_cost": 0,
    }
    return records, summary


def _write_clean_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as stream:
        for record in sorted(records, key=lambda r: r["_item_key"]):
            stream.write(json.dumps(record, allow_nan=False) + "\n")


def _write_csv(path, rows):
    if rows:
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def _summarize_ed_gamma(gamma_records, ed_records, out_dir):
    all_records = list(gamma_records)
    all_records.extend({**r, "gamma": 0.72} for r in ed_records if r["budget"] == 500 and r["method"] == "S-HetMOO")
    rows = []
    for gamma in (0.45, 0.55, 0.65, 0.72, 0.82):
        subset = [r for r in all_records if abs(r["gamma"] - gamma) < 1e-6]
        if not subset:
            raise ValueError(f"Missing gamma sweep level {gamma}")
        rows.append({
            "gamma_term": gamma, "n_seeds": len(subset),
            "oos_hv_strict_mean": float(np.mean([r["oos_hv_strict"] for r in subset])),
            "oos_hv_strict_std": float(np.std([r["oos_hv_strict"] for r in subset], ddof=1)) if len(subset) > 1 else 0.0,
            "oos_cvr_strict_mean": float(np.mean([r["oos_cvr_strict"] for r in subset])),
            "oos_hv_tol_mean": float(np.mean([r["oos_hv_tol"] for r in subset])),
            "oos_cvr_tol_mean": float(np.mean([r["oos_cvr_tol"] for r in subset])),
            "oos_mean_viol_prob": float(np.mean([r["oos_mean_viol"] for r in subset])),
            "mean_run_max_viol_prob": float(np.mean([r["oos_max_viol"] for r in subset])),
            "worst_run_max_viol_prob": float(np.max([r["oos_max_viol"] for r in subset])),
            "n_rec_mean": float(np.mean([r["n_rec"] for r in subset])),
            "all_rec_feasible_strict_rate": float(np.mean([r["n_feas_strict"] == r["n_rec"] for r in subset])),
            "optimization_evals_total": sum(r["total_evals"] for r in subset),
            "oos_evals_total": sum(r["oos_evals"] for r in subset),
            "total_physical_evals": sum(r["total_physical_evals"] for r in subset),
        })
    _write_csv(out_dir / "ed24_gamma_sweep_summary.csv", rows)


def _write_paired_differences(records, baseline_root, out_root):
    """Save seed-wise comparisons; no extra experiment or post-hoc selection."""
    paired, changes = [], []
    for task_type in ("phase4", "ed24", "microgrid24"):
        current = [r for r in records.values() if r["_task_type"] == task_type]
        if not current:
            continue
        hv, cvr = ("hv_ratio", "cvr") if task_type == "phase4" else ("oos_hv_strict", "oos_cvr_strict")
        sh = {(r["problem"], r["budget"], r["seed"]): r for r in current if r["method"] == "S-HetMOO"}
        for r in current:
            if r["method"] == "S-HetMOO":
                continue
            other = sh.get((r["problem"], r["budget"], r["seed"]))
            if other is not None:
                paired.append({"task_type": task_type, "problem": r["problem"], "budget": r["budget"],
                               "seed": r["seed"], "comparator": r["method"], "hv_metric": hv,
                               "shetmoo_minus_comparator_hv": other[hv] - r[hv],
                               "shetmoo_minus_comparator_cvr": other[cvr] - r[cvr]})
        old = {}
        for r, where in _jsonl_records(baseline_root / ARCHIVE_FILES[task_type]):
            key = r["_item_key"]
            if key in old:
                raise ValueError(f"Duplicate original comparison record at {where}")
            old[key] = r
        for r in current:
            original = old.get(r["_item_key"])
            if original is None:
                raise ValueError(f"Missing original comparison: {r['_item_key']}")
            changes.append({"task_type": task_type, "problem": r["problem"], "budget": r["budget"],
                            "method": r["method"], "seed": r["seed"], "origin": r["record_origin"],
                            "hv_metric": hv, "original_hv": original[hv], "revised_hv": r[hv],
                            "revised_minus_original_hv": r[hv] - original[hv],
                            "original_cvr": original[cvr], "revised_cvr": r[cvr],
                            "revised_minus_original_cvr": r[cvr] - original[cvr]})
    _write_csv(out_root / "paired_primary_differences.csv", paired)
    _write_csv(out_root / "original_to_revision_changes.csv", changes)


def main():
    parser = argparse.ArgumentParser(description="Validate complete revision records and then summarize")
    for name in ("manifest-dir", "shards-root", "baseline-root", "out-root"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    if args.out_root.resolve() in {(args.baseline_root / "experiments").resolve(),
                                    (args.baseline_root / "engineering_cases").resolve()}:
        raise ValueError("Revision output would overwrite preserved baseline result files")
    records, summary = collect_complete_records(args.manifest_dir, args.shards_root, args.baseline_root)
    by_type = {}
    for record in records.values():
        by_type.setdefault(record["_task_type"], []).append(record)
    outputs = {
        "microgrid24": ("results_microgrid24_caiso2024_20seeds", "microgrid24_runs.jsonl", summarize_mg),
        "ed24": ("results_ed24_v23_20seeds", "ed24_runs.jsonl", summarize_ed),
        "ablation": ("results_ablations_sensitivity_20seeds", "ablations_sensitivity_runs.jsonl", summarize_abl),
        "phase4": ("results_phase4_20seeds", "phase4_runs.jsonl", summarize_p4),
    }
    summary["outputs"] = {}
    for task_type, (directory, filename, summarize) in outputs.items():
        if task_type not in by_type:
            continue
        output_dir = args.out_root / directory
        _write_clean_jsonl(output_dir / filename, by_type[task_type])
        summarize(output_dir / filename, output_dir)
        summary["outputs"][task_type] = {"count": len(by_type[task_type]), "file": f"{directory}/{filename}"}
    if "ed24_gamma" in by_type:
        output_dir = args.out_root / "results_ed24_v23_20seeds"
        _write_clean_jsonl(output_dir / "ed24_gamma_sweep.jsonl", by_type["ed24_gamma"])
        _summarize_ed_gamma(by_type["ed24_gamma"], by_type.get("ed24", []), output_dir)
        summary["outputs"]["ed24_gamma"] = {"count": len(by_type["ed24_gamma"])}
    args.out_root.mkdir(parents=True, exist_ok=True)
    _write_paired_differences(records, args.baseline_root, args.out_root)
    summary["status"] = "complete"
    path = args.out_root / "MERGE_SUMMARY.json"
    path.write_text(json.dumps(summary, indent=2, allow_nan=False), encoding="utf-8")
    print(f"Merged {len(records)} complete records; wrote {path}")


if __name__ == "__main__":
    main()
