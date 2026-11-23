"""Focused regression cases for the revision collector's actual merge contract."""
import copy
import json

import pytest

from cluster import verify_and_merge_shards as merge


def _phase_item(method="S-HetMOO", idx=0, seed=4000):
    return {"task_type": "phase4", "problem": "HD-Nonlin-20", "method": method,
            "budget": 500, "seed": seed, "idx": idx,
            "item_key": f"phase4|HD-Nonlin-20|500|{method}|{seed}"}


def _phase_record(item):
    return {"problem": item["problem"], "method": item["method"], "budget": item["budget"],
            "seed": item["seed"], "total_evals": item["budget"], "true_hv": 1.0,
            "hv_feas": 0.8, "hv_ratio": 0.8, "igd_feas": 0.1,
            "n_rec": 2, "n_feas": 1, "cvr": 0.5, "max_viol": 0.02,
            "logvar3_rmse": 0.2, "wall_time_sec": 10.0,
            "extra": {"calibrated_q": 1.7, "rho3": 0.8},
            "_item_key": item["item_key"], "_task_type": "phase4", "_manifest_idx": item["idx"]}


def _write_fixture(root, items, records, reused=None, derived=None):
    reused, derived = reused or [], derived or []
    manifest_dir, shards_root, baseline_root = root / "manifests", root / "shards", root / "baseline"
    manifest_dir.mkdir()
    (shards_root / "wave").mkdir(parents=True)
    baseline_root.mkdir()
    manifest = {"wave": "wave", "baseline_commit": merge.BASELINE_COMMIT,
                "total_items": len(items), "total_records": len(items) + len(reused) + len(derived),
                "items": items, "reused_items": reused, "derived_items": derived}
    (manifest_dir / "wave.json").write_text(json.dumps(manifest), encoding="utf-8")
    (shards_root / "wave" / "shard.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
    return manifest_dir, shards_root, baseline_root


@pytest.mark.parametrize("case", ["corrupt", "orphan", "missing", "conflicting_duplicate"])
def test_invalid_collection_is_rejected(tmp_path, case):
    item = _phase_item()
    record = _phase_record(item)
    fixture = _write_fixture(tmp_path, [item], [record])
    shard = fixture[1] / "wave" / "shard.jsonl"
    if case == "corrupt":
        with shard.open("a", encoding="utf-8") as stream:
            stream.write('{"unfinished":\n')
    elif case == "missing":
        shard.write_text("", encoding="utf-8")
    else:
        another = copy.deepcopy(record)
        if case == "orphan":
            another["_item_key"] = "not-in-manifest"
        else:
            another["hv_ratio"] = 0.4
        with shard.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(another) + "\n")
    with pytest.raises(ValueError):
        merge.collect_complete_records(*fixture, waves=["wave"])


def test_identical_duplicates_are_counted_not_silently_discarded(tmp_path):
    item = _phase_item()
    record = _phase_record(item)
    fixture = _write_fixture(tmp_path, [item], [record, record])
    records, summary = merge.collect_complete_records(*fixture, waves=["wave"])
    assert len(records) == 1
    assert summary["waves"]["wave"]["exact_duplicates"] == 1
    assert summary["actual_count"] == summary["expected_count"] == 1


@pytest.mark.parametrize("field,value", [
    ("_manifest_idx", 1), ("_task_type", "ablation"), ("method", "wrong"),
    ("seed", 4001), ("budget", 800), ("total_evals", 499), ("total_evals", None),
    ("hv_ratio", float("nan")),
])
def test_identity_and_actual_budget_are_mandatory(tmp_path, field, value):
    item = _phase_item()
    record = _phase_record(item)
    if value is None:
        del record[field]
    else:
        record[field] = value
    fixture = _write_fixture(tmp_path, [item], [record])
    with pytest.raises(ValueError):
        merge.collect_complete_records(*fixture, waves=["wave"])


def test_missing_later_wave_never_reaches_statistics(tmp_path, monkeypatch):
    item = _phase_item()
    fixture = _write_fixture(tmp_path, [item], [_phase_record(item)])
    monkeypatch.setattr(merge, "DEFAULT_WAVES", ["wave", "absent"])
    # Call the whole command, with its default argument binding explicitly
    # replaced for this small fixture. A missing wave must precede all summaries.
    real_collect = merge.collect_complete_records
    monkeypatch.setattr(merge, "collect_complete_records",
                        lambda *args: real_collect(*args, waves=["wave", "absent"]))
    def unexpected_summary(*args):
        pytest.fail("Statistical summary was called for an incomplete panel")
    monkeypatch.setattr(merge, "summarize_p4", unexpected_summary)
    out = tmp_path / "analysis"
    monkeypatch.setattr("sys.argv", ["merge", "--manifest-dir", str(fixture[0]),
                                     "--shards-root", str(fixture[1]), "--baseline-root", str(fixture[2]),
                                     "--out-root", str(out)])
    with pytest.raises(FileNotFoundError):
        merge.main()
    assert not out.exists()


def test_unchanged_reuse_preserves_source_and_validates_original_index(tmp_path):
    item = _phase_item("Tan-GPR-KG-Fixed")
    item["original_manifest_idx"] = 17
    original = _phase_record(item)
    original["_manifest_idx"] = 17
    fixture = _write_fixture(tmp_path, [], [], reused=[item])
    archive = fixture[2] / merge.ARCHIVE_FILES["phase4"]
    archive.parent.mkdir(parents=True)
    archive.write_text(json.dumps(original) + "\n", encoding="utf-8")
    records, summary = merge.collect_complete_records(*fixture, waves=["wave"])
    reused = records[item["item_key"]]
    assert reused["source_commit"] == merge.BASELINE_COMMIT
    assert reused["_source_manifest_idx"] == 17 and reused["_manifest_idx"] == 0
    assert summary["response_costs"]["rerun"]["optimization_evals"] == 0
    original["_manifest_idx"] = 16
    archive.write_text(json.dumps(original) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Manifest index"):
        merge.collect_complete_records(*fixture, waves=["wave"])


def test_derived_ablation_has_shared_measurements_and_no_added_cost(tmp_path):
    source_item = _phase_item()
    source = _phase_record(source_item)
    item = {"task_type": "ablation", "suite": "sensitivity", "problem": source_item["problem"],
            "variant": "Default (r0=3, 19/69/12, g=0.72)", "budget": 500, "seed": 4000,
            "idx": 1, "item_key": "derived-ablation", "source_item_key": source_item["item_key"], "overrides": {}}
    fixture = _write_fixture(tmp_path, [source_item], [source], derived=[item])
    records, summary = merge.collect_complete_records(*fixture, waves=["wave"])
    derived = records[item["item_key"]]
    assert derived["igd"] == source["igd_feas"]
    assert derived["calibrated_q"] == source["extra"]["calibrated_q"]
    assert derived["wall_sec"] == source["wall_time_sec"]
    assert summary["cross_table_identity"]["pairs_checked"] == 1
    assert summary["response_costs"]["rerun"]["optimization_evals"] == 500
    assert summary["derived_rows_add_simulation_cost"] == 0
    # A shared HV alone is insufficient to claim cross-table equality.
    derived["logvar3_rmse"] += 0.1
    with pytest.raises(ValueError, match="Cross-table mismatch.*logvar3_rmse"):
        merge._cross_table_identity(records, expected_pairs=1)


def test_oos_cost_is_actual_recommendation_count_not_search_budget():
    item = {"task_type": "ed24", "item_key": "ed24|500|S-HetMOO|6001", "idx": 0,
            "budget": 500, "method": "S-HetMOO", "seed": 6001, "n_oos": 1000}
    record = {"_task_type": "ed24", "_item_key": item["item_key"], "_manifest_idx": 0,
              "budget": 500, "total_evals": 500, "method": "S-HetMOO", "seed": 6001,
              "n_oos": 1000, "n_rec": 2, "n_feas_strict": 1, "n_feas_tol": 1,
              "oos_cvr_strict": 0.5, "oos_cvr_tol": 0.5, "oos_hv_strict": 0.4, "oos_hv_tol": 0.4,
              "oos_mean_viol": 0.05, "oos_max_viol": 0.09, "wall_time_sec": 2.0,
              "oos_evals": 2000, "total_physical_evals": 2500, "oos_viol_probs": [0.01, 0.09],
              "recommended_x": [[1, 2], [2, 1]], "oos_f12": [[1.0, 2.0], [2.0, 1.0]]}
    merge._validate_record(record, item, "fixture")
    record["oos_evals"] = 0
    with pytest.raises(ValueError, match="OOS evaluation cost"):
        merge._validate_record(record, item, "fixture")
