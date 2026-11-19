from datetime import datetime
import json
from pathlib import Path
import shutil

import pytest

from research_v4.fixed_search import write_json
from research_v4.summarize_origin_ablation import HV_FIELDS, summarize


@pytest.fixture
def batch():
    # Use an ordinary workspace directory; this Windows runtime cannot read
    # pytest's private-mode temporary directories.
    folder = Path(__file__).resolve().parents[2] / "outputs" / (
        "origin_summary_test_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    folder.mkdir()
    write_json(folder / "batch_protocol.json", {
        "problems": ["RZDT1"], "models": ["isotropic"],
        "origin_rules": ["observed", "sample_min"], "seeds": {"RZDT1": [1, 2]},
        "expected_runs": 4,
    })
    events = []
    for phase, x in (("initialization", 10), ("learning", 12), ("learning", 90),
                     ("learning", 50), ("validation", 12)):
        events.extend([{"event": "decision", "phase": phase, "design": [x, 0, 0, 0, 0]},
                       {"event": "responses", "phase": phase, "values": [[0., 0., -1.]]}])
    for seed in (1, 2):
        for origin in ("observed", "sample_min"):
            directory = folder / f"{origin}_{seed}"
            directory.mkdir()
            metadata = {"problem": "RZDT1", "model": "isotropic", "origin_rule": origin, "seed": seed}
            continued = origin == "observed" and seed == 1
            write_json(directory / "protocol.json", {"metadata": metadata,
                       "continued_from": str(folder / "failure") if continued else None})
            (directory / "events.jsonl").write_text(
                "\n".join(json.dumps(row) for row in events), encoding="utf-8")
            summary = {"attempted": 5, "completed": 5,
                       "phase_attempted": {"initialization": 1, "learning": 3, "validation": 1},
                       "wall_seconds": 10.}
            if continued:
                summary["fresh_attempted"] = 3
                failure = folder / "failure"
                failure.mkdir()
                write_json(failure / "protocol.json", {"metadata": metadata})
                write_json(failure / "failure.json", {"attempted": 2, "completed": 2,
                           "phase_attempted": {"initialization": 1, "learning": 1},
                           "wall_seconds": 3., "error": "intentional fit failure"})
                (failure / "events.jsonl").write_text(
                    "\n".join(json.dumps(row) for row in events[:4]), encoding="utf-8")
            write_json(directory / "summary.json", summary)
            quality = .4 + .2 * seed + .1 * (origin == "sample_min")
            write_json(directory / "evaluation.json", {
                **{name: quality for name in HV_FIELDS},
                "selected_unsafe_count": 0, "returned_unsafe_count": 0,
                "selected_count": 1, "returned_count": 1, "empty_return": False,
                "safe_and_90percent_hv": quality >= .9,
                "selected_truth": [{"design": [12, 0, 0, 0, 0]}],
            })
    return folder


def test_continued_prefix_is_charged_once_and_pair_differences_preserved(batch):
    report = summarize(batch)
    assert report["logical_runs"] == 4
    assert report["new_physical_calls"] == 20
    assert len(report["interrupted_execution_records"]) == 1
    for row in report["runs"]:
        assert row["postinitialization_new_design_counts"] == {
            "low_x1_le15": 1, "high_x1_ge85": 1, "middle": 1, "total": 3}
        assert "selected_truth" not in row
    for pair in report["paired_differences"]:
        assert pair["sample_min_minus_observed"]["returned_feasible_hv_ratio"] == pytest.approx(.1)
    means = report["problem_model_means"][0]
    assert means["observed"]["returned_feasible_hv_ratio"] == pytest.approx(.7)
    assert means["sample_min"]["returned_feasible_hv_ratio"] == pytest.approx(.8)


def test_duplicate_completion_is_not_selected_by_quality(batch):
    shutil.copytree(batch / "sample_min_1", batch / "duplicate")
    with pytest.raises(RuntimeError, match="duplicate complete result"):
        summarize(batch)


def test_mismatched_logged_response_count_is_rejected(batch):
    event_file = batch / "sample_min_1" / "events.jsonl"
    event_file.write_text(event_file.read_text(encoding="utf-8") +
                          '\n{"event":"responses","phase":"learning","values":[[0,0,0]]}',
                          encoding="utf-8")
    with pytest.raises(RuntimeError, match="raw-response count differs"):
        summarize(batch)


def test_weight_comparison_keeps_both_models_and_charges_continuations_once(batch):
    protocol_file = batch / "batch_protocol.json"
    protocol = json.loads(protocol_file.read_text(encoding="utf-8"))
    protocol.update(models=["isotropic", "ard"], expected_runs=8,
                    comparison_field="weight_rule", comparison_levels=["standard", "extreme"],
                    weight_rules=["standard", "extreme"], origin_rules=["sample_min"])
    write_json(protocol_file, protocol)
    for directory in list(batch.iterdir()):
        if not directory.is_dir():
            continue
        run_file = directory / "protocol.json"
        run = json.loads(run_file.read_text(encoding="utf-8"))
        run["metadata"]["weight_rule"] = (
            "standard" if run["metadata"]["origin_rule"] == "observed" else "extreme")
        run["metadata"]["origin_rule"] = "sample_min"
        write_json(run_file, run)
        ard_directory = batch / ("ard_" + directory.name)
        shutil.copytree(directory, ard_directory)
        run["metadata"]["model"] = "ard"
        if run.get("continued_from"):
            run["continued_from"] = str(batch / "ard_failure")
        write_json(ard_directory / "protocol.json", run)
        evaluation_file = ard_directory / "evaluation.json"
        if evaluation_file.exists() and run["metadata"]["weight_rule"] == "extreme":
            evaluation = json.loads(evaluation_file.read_text(encoding="utf-8"))
            evaluation.update({name: evaluation[name] + .05 for name in HV_FIELDS})
            write_json(evaluation_file, evaluation)
    report = summarize(batch)
    assert report["logical_runs"] == 8
    assert report["new_physical_calls"] == 40
    assert len(report["interrupted_execution_records"]) == 2
    assert report["comparison_field"] == "weight_rule"
    assert "/weight;" in report["interpretation"]
    assert {row["weight_rule"] for row in report["runs"]} == {"standard", "extreme"}
    assert {row["origin_rule"] for row in report["runs"]} == {"sample_min"}
    for group in report["problem_model_means"]:
        expected = .15 if group["model"] == "ard" else .1
        assert group["extreme_minus_standard"]["returned_feasible_hv_ratio"] == pytest.approx(expected)
        assert "sample_min_minus_observed" not in group
    for pair in report["paired_differences"]:
        expected = .15 if pair["model"] == "ard" else .1
        assert pair["extreme_minus_standard"]["returned_feasible_hv_ratio"] == pytest.approx(expected)


def test_terminal_archive_comparison_preserves_fixed_search_rules(batch):
    protocol_file = batch / "batch_protocol.json"
    protocol = json.loads(protocol_file.read_text(encoding="utf-8"))
    protocol.update(comparison_field="terminal_archive_rule",
                    comparison_levels=["chronological", "predicted_front"],
                    origin_rule="sample_min", weight_rule="standard")
    write_json(protocol_file, protocol)
    for directory in batch.iterdir():
        if not directory.is_dir():
            continue
        run_file = directory / "protocol.json"
        run = json.loads(run_file.read_text(encoding="utf-8"))
        run["metadata"]["terminal_archive_rule"] = (
            "chronological" if run["metadata"]["origin_rule"] == "observed" else "predicted_front")
        run["metadata"].update(origin_rule="sample_min", weight_rule="standard")
        write_json(run_file, run)
        if (directory / "summary.json").exists():
            event_file = directory / "events.jsonl"
            lines = event_file.read_text(encoding="utf-8").splitlines()
            lines[-2:-2] = ['{"event":"terminal_archive","pool_size":3}',
                            '{"event":"terminal_candidates","pool_size":3}']
            event_file.write_text("\n".join(lines), encoding="utf-8")
    report = summarize(batch)
    assert report["logical_runs"] == 4
    assert report["new_physical_calls"] == 20
    assert report["comparison_field"] == "terminal_archive_rule"
    assert "/terminal_archive;" in report["interpretation"]
    assert {row["terminal_archive_rule"] for row in report["runs"]} == {
        "chronological", "predicted_front"}
    for row in report["runs"] + report["interrupted_execution_records"]:
        assert row["origin_rule"] == "sample_min"
        assert row["weight_rule"] == "standard"
    difference = report["problem_model_means"][0]["predicted_front_minus_chronological"]
    assert difference["returned_feasible_hv_ratio"] == pytest.approx(.1)
    for pair in report["paired_differences"]:
        assert pair["predicted_front_minus_chronological"]["returned_feasible_hv_ratio"] == pytest.approx(.1)
    run_file = batch / "sample_min_1" / "protocol.json"
    run = json.loads(run_file.read_text(encoding="utf-8"))
    run["metadata"]["weight_rule"] = "extreme"
    write_json(run_file, run)
    with pytest.raises(RuntimeError, match="fixed weight_rule differs"):
        summarize(batch)
