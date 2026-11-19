"""Full-budget accounting, single-load continuation and checkpoint timing."""

from pathlib import Path
import shutil
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import run_tan_v422_full_budget as subject
from research_v4 import tan_v418_terminal as terminal
from research_v4.adaptive_b_g0_step import AdaptiveStepSettings


NAME, SEED = "RZDT1", 2026100423


@pytest.fixture
def test_root():
    output = subject.ROOT / "outputs"
    path = output / f"_v422_contract_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        if output.resolve() not in path.resolve().parents:
            raise ValueError("test cleanup escaped outputs")
        shutil.rmtree(path)


def test_full_budget_prepare_and_independent_response_streams(test_root):
    result = subject.prepare(test_root)
    assert result == {"blocks": 6, "planned_search_calls": 48384,
                      "planned_total_calls_upper": 97536, "new_physical_calls": 0}
    protocol = subject._read(subject.block_dir(NAME, SEED, test_root) / "protocol.json")
    assert protocol["logical_total_calls_upper_per_arm"] == 8192
    assert protocol["checkpoints"] == [128, 512, 1024, 2048, 4096]
    assert not list(test_root.glob("*/shared/responses.jsonl"))
    design = (0, 0, 0, 0, 0)
    vectors = [subject.response_rng(NAME, SEED, arm, call, design).normal(size=3)
               for arm, call in ((0, 1), (1, 129), (2, 129), (1, 130))]
    assert len(set(map(tuple, vectors))) == 4


def test_real_low_mc_first_g1_action_and_successful_resume(test_root, monkeypatch):
    monkeypatch.setattr(subject, "SETTINGS", AdaptiveStepSettings(
        selection_paths=8, fantasies=2, evaluation_paths=16,
        search_paths=2, global_proposals=4, guided_proposals=4, archive_cap=32))
    monkeypatch.setattr(terminal, "SELECTION_PATHS", 32)
    subject.initialize(test_root, stop=1, problem=NAME, geometry_seed=SEED)
    partial = subject.status(test_root, problem=NAME, geometry_seed=SEED)
    assert all(arm["logical_search_responses"] == 1 for arm in partial["blocks"][0]["arms"])
    subject.initialize(test_root, problem=NAME, geometry_seed=SEED)
    folder = subject.block_dir(NAME, SEED, test_root)
    original = subject._physical_response
    def response(path, benchmark, problem, seed, policy, call, design, **kwargs):
        recommendation = subject._read(folder / policy / "recommendation_128.json")
        assert len(recommendation["response_prefix"]) == 128
        assert recommendation["risk_policy"] == "G1"
        assert not (folder / policy / f"response_{call}.json").exists()
        return original(path, benchmark, problem, seed, policy, call, design, **kwargs)
    monkeypatch.setattr(subject, "_physical_response", response)
    subject.run(test_root, stop=129, problem=NAME, geometry_seed=SEED, policy="G1")
    decision = subject._read(folder / "G1/decision_129.json")
    assert decision["model_diagnostics"]["risk"]["training_replicates"] == 128
    assert decision["constraint_fantasy_noise_field"] == "fixed_at_prefix_fit"
    subject._write_new(folder / "G1/pending_129.json", {
        "call": 129, "design": decision["selected_design"],
        "response_stream": subject.RESPONSE_STREAM, "physical_code": 2})
    monkeypatch.setattr(subject, "_physical_response", lambda *_a, **_k: pytest.fail("successful call repeated"))
    subject.run(test_root, stop=129, problem=NAME, geometry_seed=SEED, policy="G1")
    assert not (folder / "G1/pending_129.json").exists()
    assert subject.status(test_root, problem=NAME, geometry_seed=SEED)["completed_physical_calls"] == 129


def test_cross_512_saves_prefix_before_513_and_loads_history_once(test_root, monkeypatch):
    monkeypatch.setattr(terminal, "SELECTION_PATHS", 32)
    subject.initialize(test_root, problem=NAME, geometry_seed=SEED)
    folder = subject.block_dir(NAME, SEED, test_root)
    chosen = subject._read(folder / "geometry.json")["initial_designs"][0]
    def choose(rows, _domain, _reference, policy, **kwargs):
        return {"policy": policy, "calls_before": len(rows), "settings": vars(kwargs["settings"]),
                "arm_seed": kwargs["arm_seed"], "selected_design": chosen, "selected_type": "repeat",
                "selected_predictive_violation_probability": .02,
                "selected_model_conditional_safety_probability": .9,
                "model_diagnostics": {"objectives": [{"converged": True}, {"converged": True}],
                                      "risk": {"converged": True}}}
    monkeypatch.setattr(subject, "choose_next_action", choose)
    original_load = subject._load_arm_history
    loads = []
    def load(*args):
        loads.append(1)
        return original_load(*args)
    monkeypatch.setattr(subject, "_load_arm_history", load)
    original_response = subject._physical_response
    observed = []
    def response(path, benchmark, problem, seed, policy, call, design, **kwargs):
        if call == 513:
            record = subject._read(folder / policy / "recommendation_512.json")
            assert len(record["response_prefix"]) == 512
            assert record["response_prefix"][-1]["call"] == 512
            assert not (folder / policy / "response_513.json").exists()
            observed.append(call)
        return original_response(path, benchmark, problem, seed, policy, call, design, **kwargs)
    monkeypatch.setattr(subject, "_physical_response", response)
    subject.run(test_root, stop=512, problem=NAME, geometry_seed=SEED, policy="G0")
    assert len(loads) == 1
    assert subject.status(test_root, problem=NAME, geometry_seed=SEED)["completed_physical_calls"] == 512
    subject.run(test_root, stop=513, problem=NAME, geometry_seed=SEED, policy="G0")
    assert len(loads) == 2 and observed == [513]
    assert not (test_root / "completion.json").exists()
    assert not list(test_root.glob("*/G*/validation"))
    with pytest.raises((FileNotFoundError, ValueError)):
        subject.preflight_completed_search(test_root)


def test_failed_attempt_billed_once(test_root, monkeypatch):
    calls = []
    def failing(self, rng):
        def simulate(design):
            calls.append(design)
            raise RuntimeError("fixture failure")
        return simulate
    monkeypatch.setattr(subject.TanStressBenchmark, "make_simulator", failing)
    with pytest.raises(RuntimeError, match="fixture failure"):
        subject.initialize(test_root, stop=1, problem=NAME, geometry_seed=SEED)
    with pytest.raises(RuntimeError, match="failed physical attempt"):
        subject.initialize(test_root, stop=1, problem=NAME, geometry_seed=SEED)
    state = subject.status(test_root, problem=NAME, geometry_seed=SEED)
    assert state["attempted_physical_calls"] == 1 and state["completed_physical_calls"] == 0
    assert len(calls) == 1
