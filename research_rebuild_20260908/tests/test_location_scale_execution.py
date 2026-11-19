from dataclasses import replace
from fractions import Fraction as F
import json
from pathlib import Path
import uuid

import pytest

from research_v3 import run_location_scale_reference as runner
from research_v3.replay_location_scale_refinement import replay


def _new_output():
    base = Path(__file__).resolve().parents[1] / "audit" / "location_scale_execution_tests"
    base.mkdir(parents=True, exist_ok=True)
    return base / uuid.uuid4().hex


@pytest.mark.parametrize("settings", [dict(max_boxes=0), dict(max_profile_evaluations=True),
                                     dict(seed_start=9999, seeds=2), dict(seed_start=-1)])
def test_invalid_parameters_fail_before_output_creation(settings):
    output = _new_output()
    with pytest.raises(ValueError):
        runner.run(output, **settings)
    assert not output.exists()


def test_existing_output_is_not_modified():
    output = _new_output()
    output.mkdir()
    marker = output / "marker.txt"
    marker.write_text("untouched", encoding="utf-8")
    with pytest.raises(FileExistsError):
        runner.run(output)
    assert list(output.iterdir()) == [marker]
    assert marker.read_text(encoding="utf-8") == "untouched"


def test_nested_snapshots_precede_truth_and_actual_calls_use_max_budget(monkeypatch):
    output = _new_output()
    original_problem = runner.make_location_scale_problem()
    problem = replace(original_problem, keys=(0, 1), controls=((0, 0), (0, 1)),
                      means=(F(-1, 2), F(-2, 5)), standard_deviations=(F(1, 10),) * 2,
                      objectives=((F(1, 3), F(2, 3)), (F(2, 3), F(1, 3))),
                      corner_parameters=((F(0), F(1)),))
    monkeypatch.setattr(runner, "make_location_scale_problem", lambda: problem)
    calls, observed_seeds = [], []

    class DeterministicFixture:
        def __init__(self, problem, theta, variance, *, seed):
            observed_seeds.append(seed)
            self.used = set()

        def observe(self, key):
            latest = json.loads((output / "execution_events.jsonl").read_text(encoding="utf-8").splitlines()[-1])
            assert latest["state"] == "online_reserved" and latest["key"] == key
            assert key not in self.used
            self.used.add(key)
            calls.append(key)
            return float(problem.means[key])  # No random generator or physical simulator is invoked.

    actual_evaluator = runner.LocationScaleEvaluator

    def checked_evaluator(*args, **kwargs):
        records = [json.loads(line) for line in (output / "execution_events.jsonl").read_text(encoding="utf-8").splitlines()]
        latest_run = records[-1]["run_id"]
        frozen = [event for event in records if event["run_id"] == latest_run and event["state"] == "recommendation_frozen"]
        assert {event["budget"] for event in frozen} == {1, 2}
        for event in frozen:
            assert runner._sha256(output / event["relative_path"]) == event["sha256"]
        return actual_evaluator(*args, **kwargs)

    monkeypatch.setattr(runner, "RawLocationScaleSampler", DeterministicFixture)
    monkeypatch.setattr(runner, "LocationScaleEvaluator", checked_evaluator)
    summary = runner.run(output, seeds=1, seed_start=7, budgets=(1, 2), max_boxes=4, max_profile_evaluations=8)
    assert observed_seeds == [7, 7]
    assert len(calls) == 4
    assert summary["runs"] == 2 and summary["nested_terminal_rows"] == 4
    assert summary["counts"]["online_reserved"] == summary["counts"]["online_completed"] == 4
    assert summary["counts"]["independent_evaluation_calls"] == 0
    source_results_hash = runner._sha256(output / "run_results.json")
    replay_output = _new_output()
    original_read_text = Path.read_text

    def checked_read_text(path, *args, **kwargs):
        if path.resolve() == (output / "run_results.json").resolve():
            events = original_read_text(replay_output / "execution_events.jsonl", encoding="utf-8").splitlines()
            assert json.loads(events[-1])["state"] == "all_replay_recommendations_frozen"
        return original_read_text(path, *args, **kwargs)

    def forbidden_sampler(*args, **kwargs):
        raise AssertionError("A numerical replay must not instantiate a simulator")

    monkeypatch.setattr(Path, "read_text", checked_read_text)
    monkeypatch.setattr(runner, "RawLocationScaleSampler", forbidden_sampler)
    refined = replay(output, replay_output, max_boxes=8, max_profile_evaluations=32)
    assert refined["replayed_existing_responses"] == 4
    assert refined["new_online_trajectory_calls"] == refined["new_independent_evaluation_calls"] == 0
    assert refined["nested_terminal_rows"] == 4
    assert runner._sha256(output / "run_results.json") == source_results_hash
