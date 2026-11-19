"""Fresh G0/G1 search chronology, fixed-scale terminal fit and accounting."""

import json
from pathlib import Path
import shutil
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import run_tan_v421_comparison as pilot
from research_v4 import tan_v418_terminal as terminal
from research_v4.adaptive_b_g0_step import AdaptiveStepSettings, action_rngs


@pytest.fixture
def test_root():
    output = Path(__file__).resolve().parents[2] / "outputs"
    path = output / f"_v421_contract_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        if output.resolve() not in path.resolve().parents:
            raise ValueError("test cleanup escaped outputs")
        shutil.rmtree(path)


def test_prepare_and_independent_full_vector_streams(test_root):
    result = pilot.prepare(test_root, problem="RZDT1", geometry_seed=2026100421)
    folder = pilot.block_dir("RZDT1", 2026100421, test_root)
    geometry = pilot._read(folder / "geometry.json")
    protocol = pilot._read(folder / "protocol.json")
    assert result == {"blocks": 1, "planned_search_calls": 256,
                      "planned_total_calls_upper": 8448, "new_physical_calls": 0}
    assert not (folder / "shared/responses.jsonl").exists()
    assert len({tuple(p) for p in geometry["initial_designs"]}) == 16
    assert len(geometry["schedule"]) == 128
    assert len({tuple(p) for p in geometry["panel"]}) == 256
    assert [protocol[key] for key in ("response_stream", "action_stream", "panel_stream",
                                     "geometry_stream", "terminal_stream", "validation_stream")] == [
        20261121, 20261122, 20261123, 20261124, 20261125, 20261126]
    design = geometry["initial_designs"][0]
    vectors = [pilot.response_rng("RZDT1", 2026100421, arm, call, design).normal(size=3)
               for arm, call in ((0, 1), (0, 2), (1, 129), (2, 129))]
    assert len({tuple(vector) for vector in vectors}) == 4
    np.testing.assert_array_equal(vectors[2], pilot.response_rng(
        "RZDT1", 2026100421, 1, 129, design).normal(size=3))
    rngs = action_rngs(pilot.ACTION_STREAM, 1, 20261004219, "G1", 1)
    assert len({tuple(rng.normal(size=3)) for rng in rngs.values()}) == 4
    first = action_rngs(pilot.ACTION_STREAM, 1, 20261004219, "G0", 1)
    second = action_rngs(pilot.ACTION_STREAM, 1, 20261004219, "G1", 1)
    assert not np.array_equal(first["selection"].normal(size=3), second["selection"].normal(size=3))


def test_actual_small_budget_g1_search_has_matching_prefix_terminal_and_query(test_root, monkeypatch):
    monkeypatch.setattr(pilot, "SETTINGS", AdaptiveStepSettings(
        selection_paths=8, fantasies=2, evaluation_paths=16,
        search_paths=2, global_proposals=4, guided_proposals=4, archive_cap=32))
    monkeypatch.setattr(terminal, "SELECTION_PATHS", 32)
    terminal_fits = []
    actual_fit = terminal.fit_constraint_risk

    def fit_terminal(x, designs, raw_g, **kwargs):
        terminal_fits.append((len(raw_g), kwargs.copy()))
        return actual_fit(x, designs, raw_g, **kwargs)

    monkeypatch.setattr(terminal, "fit_constraint_risk", fit_terminal)
    name, seed = "RZDT1", 2026100421
    initialized = pilot.initialize(test_root, problem=name, geometry_seed=seed)
    assert initialized["physical_calls_in_selected_blocks"] == 128
    folder = pilot.block_dir(name, seed, test_root)
    physical = pilot._physical_response
    observed_prefixes = []

    def response(path, benchmark, problem, geometry_seed, arm, call, design, **kwargs):
        recommendation = pilot._read(folder / arm / "recommendation_128.json")
        decision = pilot._read(folder / arm / f"decision_{call}.json")
        query = pilot._read(folder / arm / f"shadow_{call}.json")
        assert recommendation["risk_policy"] == "G1"
        assert recommendation["training_responses"] == decision["calls_before"] == query["training_responses"] == 128
        assert len(recommendation["response_prefix"]) == 128
        assert not (folder / arm / f"response_{call}.json").exists()
        observed_prefixes.append(len(recommendation["response_prefix"]))
        return physical(path, benchmark, problem, geometry_seed, arm, call, design, **kwargs)

    monkeypatch.setattr(pilot, "_physical_response", response)
    result = pilot.run(test_root, stop=129, problem=name, geometry_seed=seed, policy="G1")
    assert result["completed_learning_by_arm"] == {f"{name}_{seed}/G1": 1}
    assert observed_prefixes == [128]
    assert terminal_fits == [(128, {"residual": False, "heteroscedastic": True})]
    decision = pilot._read(folder / "G1/decision_129.json")
    assert decision["risk_training_responses"] == 128
    assert decision["constraint_fantasy_noise_field"] == "fixed_at_prefix_fit"
    assert decision["model_diagnostics"]["risk"]["training_replicates"] == 128
    query = pilot._read(folder / "G1/shadow_129.json")
    assert set(query["points"][0]) == {"design", "visited", "G1"}
    assert len(list((folder / "G1").glob("response_*.json"))) == 1
    assert not (folder / "G0/response_129.json").exists()
    geometry = pilot._read(folder / "geometry.json")
    _, _, benchmark = pilot._context(name, seed, test_root)
    rows = pilot._arm_history(folder, geometry, benchmark.domain, "G1", 130)
    assert len(rows) == 129
    assert rows[-1]["call"] == 129
    monkeypatch.setattr(pilot, "_physical_response", lambda *_a, **_k: pytest.fail("saved response repeated"))
    assert pilot.run(test_root, stop=129, problem=name, geometry_seed=seed, policy="G1")[
        "completed_learning_by_arm"] == {f"{name}_{seed}/G1": 1}


def test_failed_initial_response_is_retained_and_not_retried(test_root, monkeypatch):
    attempts = []

    def failing_simulator(self, rng):
        def simulate(design):
            attempts.append(list(design))
            raise RuntimeError("fixture physical failure")
        return simulate

    monkeypatch.setattr(pilot.TanStressBenchmark, "make_simulator", failing_simulator)
    with pytest.raises(RuntimeError, match="fixture physical failure"):
        pilot.initialize(test_root, stop=1, problem="RZDT1", geometry_seed=2026100421)
    folder = pilot.block_dir("RZDT1", 2026100421, test_root) / "shared"
    assert (folder / "pending_1.json").exists()
    assert (folder / "failure_1.json").exists()
    with pytest.raises(RuntimeError, match="failed physical attempt"):
        pilot.initialize(test_root, stop=1, problem="RZDT1", geometry_seed=2026100421)
    assert len(attempts) == 1


def test_success_saved_before_pending_cleanup_resumes_without_another_response(test_root, monkeypatch):
    name, seed = "RZDT1", 2026100421
    pilot.initialize(test_root, stop=1, problem=name, geometry_seed=seed)
    folder = pilot.block_dir(name, seed, test_root)
    row = pilot._read(folder / "geometry.json")["schedule"][0]
    pilot._write_new(folder / "shared/pending_1.json", {
        "call": 1, "design": row, "response_stream": pilot.RESPONSE_STREAM, "physical_code": 0})
    monkeypatch.setattr(pilot, "_physical_response", lambda *_a, **_k: pytest.fail("successful call repeated"))
    result = pilot.initialize(test_root, stop=1, problem=name, geometry_seed=seed)
    assert result["physical_calls_in_selected_blocks"] == 1
    assert not (folder / "shared/pending_1.json").exists()


def test_completed_search_rejects_changed_recommendation_prefix_and_checkpoint(test_root, monkeypatch):
    name, seed = "RZDT1", 2026100421
    monkeypatch.setattr(pilot, "BLOCKS", ((name, seed),))
    monkeypatch.setattr(terminal, "SELECTION_PATHS", 32)
    pilot.initialize(test_root, problem=name, geometry_seed=seed)
    folder = pilot.block_dir(name, seed, test_root)
    chosen = pilot._read(folder / "geometry.json")["initial_designs"][0]

    def choose(rows, domain, reference, policy, **kwargs):
        return {"policy": policy, "calls_before": len(rows),
                "arm_seed": kwargs["arm_seed"], "selected_design": chosen,
                "selected_type": "repeat", "selected_predictive_violation_probability": .02,
                "selected_model_conditional_safety_probability": .9}

    actual_response = pilot._physical_response

    def response(path, benchmark, problem, geometry_seed, arm, call, design, **kwargs):
        assert (folder / arm / "recommendation_128.json").exists()
        if call >= 161:
            assert (folder / arm / "recommendation_160.json").exists()
            assert (folder / arm / "shadow_terminal_160.json").exists()
        return actual_response(path, benchmark, problem, geometry_seed, arm, call, design, **kwargs)

    monkeypatch.setattr(pilot, "choose_next_action", choose)
    monkeypatch.setattr(pilot, "_physical_response", response)
    assert pilot.run(test_root, problem=name, geometry_seed=seed)["global_complete"]
    completion = pilot.preflight_completed_search(test_root)
    assert completion["actual_search_calls"] == 256
    assert completion["shared_calls"] == 128
    path = folder / "G1/recommendation_192.json"
    original = path.read_text(encoding="utf-8")
    changed = json.loads(original)
    changed["response_prefix"][-1]["response"][2] += .25
    path.write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(ValueError, match="differs from search prefix"):
        pilot.preflight_completed_search(test_root)
    changed = json.loads(original)
    changed["checkpoint"] = 191
    path.write_text(json.dumps(changed), encoding="utf-8")
    with pytest.raises(ValueError, match="differs from search prefix"):
        pilot.preflight_completed_search(test_root)
