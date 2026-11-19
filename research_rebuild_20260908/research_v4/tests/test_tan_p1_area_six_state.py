"""The six-block experiment screens all prefixes before conditional spending."""

from pathlib import Path

import pytest
import numpy as np

from research_v4 import run_tan_p1_area_six_state as runner
from research_v4.adaptive_b_g0_step import _objective_reference_path_support


def _decision(problem, seed, *, gain=0., support=1):
    return {
        "policy": "P1_B", "calls_before": 128,
        "response_stream": runner.RESPONSE_STREAM,
        "settings": vars(runner.pilot.SETTINGS),
        "candidate_diagnostics": {
            "candidate_rule": "P1", "global_attempts": 64,
            "guided_attempts": 192, "coordinate_scans": 360},
        "candidate_pool": [[0, 0, 0, 0, 0]],
        "independent_action_scores": [{"paired_gain": 0.} for _ in range(15)]
        + [{"paired_gain": gain}],
        "objective_reference_path_support": {
            "paths_total": 128, "paths_with_any_candidate": support,
            "candidate_path_pairs": support,
            "candidates_with_any_path": int(support > 0)},
        "selected_design": [0, 0, 0, 0, 0],
        "seconds": {"fit": 1., "candidate": 2.,
                    "selection": 3., "evaluation": 4.},
    }


def test_trigger_requires_exact_all_zero_gain_and_objective_path_support():
    problem, seed = runner.ARMS[0]
    reference = [1.1, 4.4]
    assert runner._screening_record(_decision(problem, seed), problem,
                                    seed, reference)["triggered"]
    assert not runner._screening_record(
        _decision(problem, seed, gain=1e-15), problem,
        seed, reference)["triggered"]
    assert not runner._screening_record(
        _decision(problem, seed, support=0), problem,
        seed, reference)["triggered"]


def test_joint_objective_reference_support_counts_paths_not_marginals():
    paths = np.array([
        [[.2, 2.], [2., .3]],
        [[.2, .4], [2., 2.]],
        [[.2, .4], [.3, .5]],
    ])
    result = _objective_reference_path_support(paths, (1., 1.))
    assert result == {"paths_total": 3, "paths_with_any_candidate": 2,
                      "candidate_path_pairs": 3,
                      "candidates_with_any_path": 2}


def test_only_pre_response_triggered_blocks_continue(monkeypatch):
    calls = []
    monkeypatch.setattr(runner.pilot, "run_steps", lambda *args, **kwargs:
                        calls.append((args, kwargs)))
    root = Path("virtual_six_state")
    saved = {}
    monkeypatch.setattr(runner.pilot, "_read", lambda path: saved[str(path)])
    monkeypatch.setattr(Path, "exists", lambda path: str(path) in saved)
    records = []
    for index, (problem, seed) in enumerate(runner.ARMS):
        arm = runner.arm_dir(problem, seed, root)
        decision = _decision(problem, seed, support=1 if index == 3 else 0)
        saved[str(arm / "P1_B/decision_129.json")] = decision
        record = runner._screening_record(decision, problem, seed, [1.1, 4.4])
        if record["triggered"]:
            area_design = [1, 0, 0, 0, 0]
            saved[str(arm / "P1_B_AREA/decision_129.json")] = {
                "selected_design": area_design}
            record["P1_B_AREA_selected_design"] = area_design
        saved[str(arm / "screening.json")] = record
        records.append(record)
    saved[str(root / "screening_summary.json")] = runner._summary(records)
    result = runner.run_triggered(root, stop=129)
    assert result["triggered_blocks"] == 1
    assert result["total_calls_if_advanced_to_stop"] == 770
    assert len(calls) == 1
    assert calls[0][0][1:] == ("RZDT2", 2026092714, 129)
    assert calls[0][1]["response_stream"] == runner.RESPONSE_STREAM


def test_all_six_initial_prefixes_required_before_screening(monkeypatch):
    seen = []

    def incomplete(*args):
        seen.append(args[1])
        raise ValueError("missing shared prefix")

    monkeypatch.setattr(runner.pilot, "_context", incomplete)
    monkeypatch.setattr(runner, "_baseline_decision", lambda *args:
                        pytest.fail("screened before all six prefixes existed"))
    with pytest.raises(ValueError, match="missing shared prefix"):
        runner.screen_all(Path("virtual_six_state"))
    assert len(seen) == 1


def test_prepared_schedules_use_new_stream_without_physical_responses(monkeypatch):
    calls = []
    monkeypatch.setattr(runner.pilot, "prepare_initialization",
                        lambda *args, **kwargs: calls.append((args, kwargs)))
    result = runner.prepare_all(Path("virtual_six_state"))
    assert result["scheduled_shared_calls"] == 768
    assert result["new_physical_calls"] == 0
    assert len(calls) == 6
    assert [(row[0][1], row[0][2]) for row in calls] == list(runner.ARMS)
    assert all(row[1]["response_stream"] == runner.RESPONSE_STREAM
               for row in calls)
