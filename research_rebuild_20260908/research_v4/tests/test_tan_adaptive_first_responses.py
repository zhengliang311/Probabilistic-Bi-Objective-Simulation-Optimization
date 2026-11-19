"""Both choices must be fixed before the first adaptive physical responses."""

import json
from pathlib import Path
from uuid import uuid4

import pytest

from research_v4 import run_tan_adaptive_first_responses as first
from research_v4.discrete import DiscreteDomain


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _test_arm():
    return (Path(__file__).resolve().parents[2] / "outputs" /
            "tan_adaptive_first_response_tests" / uuid4().hex / "arm")


def test_both_choices_precede_one_response_each_and_rerun_does_not_replay(monkeypatch):
    arm = _test_arm()
    _write(arm / "shared/protocol.json", {
        "problem": "RZDT1", "arm_seed": 2026092713, "response_stream": 20260930})
    _write(arm / "shared/summary.json", {"attempted": 128, "completed": 128})
    decision = {"calls_before": 128, "learning_step": 1,
                "response_stream": 20260930, "arm_seed": 2026092713,
                "candidate_pool": [[0], [1]], "selected_pool_index": 1,
                "selected_design": [1]}
    for policy in ("B", "G0"):
        _write(arm / policy / "decision_129.json", {**decision, "policy": policy})

    calls = []
    class Simulator:
        domain = DiscreteDomain((range(2),))

        def __init__(self, *args):
            pass

        def make_simulator(self, rng):
            def respond(design):
                assert (arm / "B/decision_129.json").exists()
                assert (arm / "G0/decision_129.json").exists()
                calls.append(tuple(design))
                return (float(rng.normal()), 2., -.1)
            return respond

    monkeypatch.setattr(first, "TanStressBenchmark", Simulator)
    result = first.run_first_responses(arm, "RZDT1", 2026092713)
    assert result["actual_physical_calls"] == 130
    assert calls == [(1,), (1,)]
    assert not list(arm.glob("*/pending_129.json"))
    again = first.run_first_responses(arm, "RZDT1", 2026092713)
    assert again["actual_physical_calls"] == 130
    assert calls == [(1,), (1,)]


def test_missing_second_decision_prevents_first_physical_call(monkeypatch):
    arm = _test_arm()
    _write(arm / "shared/protocol.json", {
        "problem": "RZDT1", "arm_seed": 2026092713, "response_stream": 20260930})
    _write(arm / "shared/summary.json", {"attempted": 128, "completed": 128})
    _write(arm / "B/decision_129.json", {
        "policy": "B", "calls_before": 128, "learning_step": 1,
        "response_stream": 20260930, "arm_seed": 2026092713,
        "candidate_pool": [[0], [1]], "selected_pool_index": 1,
        "selected_design": [1]})
    class Benchmark:
        domain = DiscreteDomain((range(2),))

        def __init__(self, *args):
            pass

        def make_simulator(self, rng):
            pytest.fail("physical simulator must not be constructed")

    monkeypatch.setattr(first, "TanStressBenchmark", Benchmark)
    with pytest.raises(FileNotFoundError):
        first.run_first_responses(arm, "RZDT1", 2026092713)
