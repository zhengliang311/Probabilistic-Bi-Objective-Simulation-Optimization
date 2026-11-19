"""Focused contract checks for the paired G0 KG experiment."""

import json
from pathlib import Path
import shutil
from uuid import uuid4

import pytest

from research_v4 import run_tan_v417_prospective as pilot


@pytest.fixture
def test_root():
    output = Path(__file__).resolve().parents[2] / "outputs"
    path = output / f"_v417_contract_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        target = path.resolve()
        if output.resolve() not in target.parents:
            raise ValueError("test cleanup escaped outputs")
        shutil.rmtree(target)


def test_preparation_is_response_free_and_uses_new_geometry(test_root):
    result = pilot.prepare(test_root, problem="RZDT1", geometry_seed=2026100417)
    folder = pilot.block_dir("RZDT1", 2026100417, test_root)
    geometry = pilot._read(folder / "geometry.json")
    protocol = pilot._read(folder / "protocol.json")
    assert result["new_physical_calls"] == 0
    assert not (folder / "shared/responses.jsonl").exists()
    assert len({tuple(point) for point in geometry["initial_designs"]}) == 16
    assert len({tuple(point) for point in geometry["panel"]}) == 256
    assert not {tuple(point) for point in geometry["initial_designs"]} & {
        tuple(point) for point in geometry["panel"]}
    assert protocol["response_stream"] == 20261101
    assert protocol["action_stream"] == 20261102
    assert protocol["panel_stream"] == 20261103
    assert protocol["geometry_stream"] == 20261104


def test_first_actions_and_shadows_precede_either_response_and_fixed8_can_repeat(
        test_root, monkeypatch):
    problem, seed = "RZDT1", 2026100417
    pilot.prepare(test_root, problem=problem, geometry_seed=seed)
    folder = pilot.block_dir(problem, seed, test_root)
    geometry = pilot._read(folder / "geometry.json")
    shared = folder / "shared"
    shared.mkdir()
    with (shared / "responses.jsonl").open("w", encoding="utf-8") as handle:
        for call, design in enumerate(geometry["schedule"], 1):
            handle.write(json.dumps({"call": call, "design": design,
                                     "response": [.1, .2, -.1]}) + "\n")
    chosen = geometry["initial_designs"][0]
    chooser_inputs = []
    physical = []

    def choose(rows, domain, reference, policy, **kwargs):
        chooser_inputs.append((len(rows), policy, kwargs["stream"],
                               kwargs["arm_seed"]))
        return {"policy": policy, "calls_before": len(rows),
                "arm_seed": kwargs["arm_seed"], "selected_design": chosen,
                "selected_type": "repeat", "settings": vars(pilot.SETTINGS)}

    def shadow(path, rows, domain, problem, seed, arm, designs, **kwargs):
        record = {"training_responses": len(rows), "phase": kwargs["phase"],
                  "arm": arm, "selected_design": kwargs.get("selected_design")}
        if not path.exists():
            pilot._write_new(path, record)
        return record

    def respond(path, benchmark, problem, seed, arm, call, design, **kwargs):
        assert (folder / "first_action_match.json").exists()
        assert (folder / "sequential/decision_129.json").exists()
        assert (folder / "fixed8/decision_129.json").exists()
        assert (folder / "sequential/shadow_129.json").exists()
        assert (folder / "fixed8/shadow_129.json").exists()
        assert (folder / arm / f"shadow_{call if arm == 'sequential' else 129}.json").exists()
        physical.append((arm, call, tuple(design)))
        pilot._write_new(folder / arm / f"response_{call}.json", {
            "call": call, "design": list(design), "response": [.1, .2, -.1],
            "response_stream": pilot.RESPONSE_STREAM,
            "physical_code": pilot.ARM_CODES[arm]})

    monkeypatch.setattr(pilot, "choose_next_action", choose)
    monkeypatch.setattr(pilot, "_save_shadow", shadow)
    monkeypatch.setattr(pilot, "_physical_response", respond)
    result = pilot.run_continuations(test_root, stop=136, problem=problem,
                                     geometry_seed=seed)
    first = pilot._read(folder / "first_action_match.json")
    assert (first["design"], first["type"]) == (chosen, "repeat")
    assert first["both_pre_response_shadows_saved"]
    assert chooser_inputs == [(128+i, "G0", 20261102,
                               seed*10+pilot.ACTION_ARM_SEED_CODE)
                              for i in range(8)]
    assert [call for arm, call, _ in physical if arm == "sequential"] == list(range(129, 137))
    assert [call for arm, call, _ in physical if arm == "fixed8"] == list(range(129, 137))
    assert {point for arm, _, point in physical if arm == "fixed8"} == {tuple(chosen)}
    assert sorted(path.name for path in (folder / "fixed8").glob("decision_*.json")) == [
        "decision_129.json"]
    assert result["physical_calls_in_selected_blocks"] == 144


def test_response_rngs_distinguish_arms_without_physical_crn():
    seq = pilot.response_rng("RZDT5", 2026100418,
                             pilot.ARM_CODES["sequential"], 129).standard_normal(3)
    fixed = pilot.response_rng("RZDT5", 2026100418,
                               pilot.ARM_CODES["fixed8"], 129).standard_normal(3)
    assert (seq != fixed).any()
