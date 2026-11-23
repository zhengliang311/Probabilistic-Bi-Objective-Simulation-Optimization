"""Shard persistence regressions: no simulation is performed by these tests."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from cluster import shard_worker as worker


def _item(idx=0):
    return {
        "idx": idx, "item_key": f"phase4|test|10|method|{100 + idx}",
        "task_type": "phase4", "problem": "test", "method": "method",
        "budget": 10, "seed": 100 + idx,
    }


def _record(item):
    return {
        "_item_key": item["item_key"], "_task_type": item["task_type"],
        "_manifest_idx": item["idx"], "problem": item["problem"],
        "method": item["method"], "budget": item["budget"],
        "seed": item["seed"], "total_evals": item["budget"], "hv_ratio": 0.4,
    }


@pytest.mark.parametrize("issue", ["truncated", "duplicate", "unknown", "identity", "budget"])
def test_resume_rejects_bad_records_without_rewriting(tmp_path, issue):
    item = _item()
    rec = _record(item)
    if issue == "unknown":
        rec["_item_key"] = "another-item"
    elif issue == "identity":
        rec["seed"] += 1
    elif issue == "budget":
        rec["total_evals"] -= 1
    text = json.dumps(rec) + "\n"
    if issue == "truncated":
        text += '{"_item_key":'
    elif issue == "duplicate":
        text += text
    path = tmp_path / "shard.jsonl"
    path.write_text(text, encoding="utf-8")
    state_dir = tmp_path / "shard.items"
    state_dir.mkdir()
    with pytest.raises(ValueError):
        worker._load_existing([item], path, state_dir)
    assert path.read_text(encoding="utf-8") == text


def test_completed_child_record_recovers_without_reexecution(tmp_path, monkeypatch):
    item = _item()
    state_dir = tmp_path / "shard.items"
    state_dir.mkdir()
    calls = []
    monkeypatch.setattr(worker, "_exec_item", lambda it: calls.append(it["item_key"]) or _record(it))
    result = worker._execute_logged_item(item, state_dir)
    assert result["ok"]
    path = tmp_path / "shard.jsonl"
    # Simulate parent interruption after child completion but before JSONL append.
    records, unresolved = worker._load_existing([item], path, state_dir)
    assert set(records) == {item["item_key"]} and not unresolved
    first = path.read_text(encoding="utf-8")
    worker._load_existing([item], path, state_dir)
    assert path.read_text(encoding="utf-8") == first
    assert calls == [item["item_key"]]


def test_interrupted_started_item_remains_unresolved(tmp_path):
    item = _item()
    state_dir = tmp_path / "shard.items"
    state_dir.mkdir()
    worker._write_json(worker._item_path(state_dir, item, "started"), {"item": item})
    records, unresolved = worker._load_existing([item], tmp_path / "shard.jsonl", state_dir)
    assert not records and unresolved == [item["item_key"]]


def _configure_main(tmp_path, monkeypatch, items):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"wave": "test", "items": items}), encoding="utf-8")
    output = tmp_path / "output"
    monkeypatch.setattr(sys, "argv", [
        "shard_worker", "--manifest", str(manifest), "--start", "0", "--end", str(len(items)),
        "--workers", "2", "--out-dir", str(output), "--shard-tag", "s0",
    ])
    monkeypatch.setattr(worker, "ProcessPoolExecutor", ThreadPoolExecutor)
    return output


def test_failed_fit_preserves_responses_and_other_items_complete(tmp_path, monkeypatch):
    from baselines.sota_baselines import BaselineFitError

    items = [_item(0), _item(1)]
    output = _configure_main(tmp_path, monkeypatch, items)
    calls = []
    X, Y = np.array([[0, 1], [1, 0]]), np.array([[0.3, 0.2, 0.1], [0.4, 0.1, -0.1]])

    def execute(it):
        calls.append(it["item_key"])
        if it["idx"] == 0:
            raise BaselineFitError.from_observations("method", it["seed"], 2, X, Y, RuntimeError("fit failed"))
        return _record(it)

    monkeypatch.setattr(worker, "_exec_item", execute)
    with pytest.raises(RuntimeError, match="no automatic reevaluation"):
        worker.main()
    assert not (output / "s0.done.json").exists()
    records = [json.loads(line) for line in (output / "s0.jsonl").read_text().splitlines()]
    assert [r["_item_key"] for r in records] == [items[1]["item_key"]]
    failed = json.loads((output / "s0.items/item_000000.failed.json").read_text())
    assert failed["diagnostics"]["observed_evals"] == 2
    with np.load(output / "s0.items" / failed["response_artifact"]) as saved:
        np.testing.assert_array_equal(saved["observed_x"], X)
        np.testing.assert_array_equal(saved["observed_y"], Y)
    calls_before_resume = list(calls)
    with pytest.raises(RuntimeError, match="no automatic reevaluation"):
        worker.main()
    assert calls == calls_before_resume


def test_completion_marker_records_identities_and_budget(tmp_path, monkeypatch):
    items = [_item(0), _item(1)]
    output = _configure_main(tmp_path, monkeypatch, items)
    calls = []
    monkeypatch.setattr(worker, "_exec_item", lambda it: calls.append(it["item_key"]) or _record(it))
    worker.main()
    marker_path = output / "s0.done.json"
    marker_text = marker_path.read_text()
    marker = json.loads(marker_text)
    assert marker["expected_items"] == items
    assert marker["actual_item_keys"] == sorted(it["item_key"] for it in items)
    assert marker["actual_optimization_evals"] == marker["expected_optimization_evals"] == 20
    assert marker["actual_oos_evals"] == 0 and marker["actual_physical_evals"] == 20
    worker.main()
    assert len(calls) == 2 and marker_path.read_text() == marker_text


def test_independent_evaluation_cost_must_match_recommendations():
    item = _item()
    item.update(task_type="ed24", n_oos=1000)
    rec = _record(item)
    rec.update(n_oos=1000, n_rec=3, oos_evals=3000, total_physical_evals=3010)
    worker._validate_record(rec, item)
    rec["oos_evals"] = 2000
    with pytest.raises(ValueError, match="independent-evaluation cost"):
        worker._validate_record(rec, item)
