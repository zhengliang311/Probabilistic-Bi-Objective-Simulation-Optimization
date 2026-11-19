"""Focused chronology and call-accounting checks for the 192-call study."""

import json
from pathlib import Path
import shutil
from uuid import uuid4

import pytest

from research_v4 import run_tan_v418_prospective as pilot


@pytest.fixture
def test_root():
    output = Path(__file__).resolve().parents[2] / "outputs"
    path = output / f"_v418_contract_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        target = path.resolve()
        if output.resolve() not in target.parents:
            raise ValueError("test cleanup escaped outputs")
        shutil.rmtree(target)


def _put_shared(folder, schedule):
    shared = folder / "shared"
    shared.mkdir()
    with (shared / "responses.jsonl").open("w", encoding="utf-8") as handle:
        for call, design in enumerate(schedule, 1):
            handle.write(json.dumps({"call": call, "design": design,
                                     "response": [.1, .2, -.1]}) + "\n")


def test_preparation_has_192_call_budget_and_no_response(test_root):
    result = pilot.prepare(test_root, problem="RZDT1", geometry_seed=2026100419)
    folder = pilot.block_dir("RZDT1", 2026100419, test_root)
    geometry = pilot._read(folder / "geometry.json")
    protocol = pilot._read(folder / "protocol.json")
    assert result == {"blocks": 1, "planned_physical_calls": 192,
                      "new_physical_calls": 0}
    assert not (folder / "shared/responses.jsonl").exists()
    assert len({tuple(point) for point in geometry["initial_designs"]}) == 16
    assert len({tuple(point) for point in geometry["panel"]}) == 256
    assert not {tuple(point) for point in geometry["initial_designs"]} & {
        tuple(point) for point in geometry["panel"]}
    assert [protocol[key] for key in ("geometry_stream", "response_stream",
                                     "action_stream", "panel_stream",
                                     "terminal_stream")] == [
        20261114, 20261111, 20261112, 20261113, 20261115]
    assert (protocol["shared_calls"], protocol["learning_calls"],
            protocol["planned_physical_calls"]) == (128, 64, 192)


def test_checkpoint_and_query_precede_each_next_response(test_root, monkeypatch):
    problem, seed = "RZDT1", 2026100419
    pilot.prepare(test_root, problem=problem, geometry_seed=seed)
    folder = pilot.block_dir(problem, seed, test_root)
    geometry = pilot._read(folder / "geometry.json")
    _put_shared(folder, geometry["schedule"])
    chosen = geometry["initial_designs"][0]
    chosen_calls = []
    physical = []

    def choose(rows, domain, reference, policy, **kwargs):
        chosen_calls.append((len(rows), policy, kwargs["stream"],
                             kwargs["arm_seed"]))
        return {"policy": policy, "calls_before": len(rows),
                "arm_seed": kwargs["arm_seed"], "selected_design": chosen,
                "selected_type": "repeat"}

    def shadow(path, rows, domain, problem, seed, arm, designs, **kwargs):
        record = {"training_responses": len(rows), "phase": kwargs["phase"],
                  "arm": arm, "selected_design": kwargs.get("selected_design")}
        pilot._save_or_match(path, record)
        return record

    def recommend(path, rows, domain, reference, **kwargs):
        assert len(rows) == kwargs["checkpoint"]
        pilot._save_or_match(path, {"checkpoint": len(rows),
                                    "training_responses": len(rows),
                                    "recommended_designs": [chosen]})

    def respond(path, benchmark, problem, seed, arm, call, design, **kwargs):
        assert (folder / "shared/recommendation_128.json").exists()
        assert (folder / "shared/shadow_128.json").exists()
        if call >= 161:
            assert (folder / "sequential/recommendation_160.json").exists()
            assert (folder / "sequential/shadow_terminal_160.json").exists()
        decision = pilot._read(folder / arm / f"decision_{call}.json")
        query = pilot._read(folder / arm / f"shadow_{call}.json")
        assert decision["calls_before"] == query["training_responses"] == call-1
        assert query["selected_design"] == decision["selected_design"] == list(design)
        physical.append(call)
        pilot._write_new(folder / arm / f"response_{call}.json", {
            "call": call, "design": list(design), "response": [.1, .2, -.1],
            "response_stream": pilot.RESPONSE_STREAM,
            "physical_code": pilot.ARM_CODES[arm]})

    monkeypatch.setattr(pilot, "choose_next_action", choose)
    monkeypatch.setattr(pilot, "_save_shadow", shadow)
    monkeypatch.setattr(pilot, "save_checkpoint_recommendation", recommend)
    monkeypatch.setattr(pilot, "_physical_response", respond)
    first = pilot.run_continuations(test_root, stop=160, problem=problem,
                                    geometry_seed=seed)
    assert first["physical_calls_in_selected_blocks"] == 160
    assert not (folder / "sequential/response_161.json").exists()
    assert (folder / "sequential/recommendation_160.json").exists()
    last = pilot.run_continuations(test_root, stop=192, problem=problem,
                                   geometry_seed=seed)
    assert last["physical_calls_in_selected_blocks"] == 192
    assert physical == list(range(129, 193))
    assert [row[0] for row in chosen_calls] == list(range(128, 192))
    assert all(row[1:] == ("G0", pilot.ACTION_STREAM,
                           seed*10+pilot.ACTION_ARM_SEED_CODE)
               for row in chosen_calls)
    assert (folder / "sequential/recommendation_192.json").exists()
    assert (folder / "sequential/shadow_terminal_192.json").exists()


def test_missing_pre_response_checkpoint_prevents_resume(test_root):
    problem, seed = "RZDT1", 2026100419
    pilot.prepare(test_root, problem=problem, geometry_seed=seed)
    folder = pilot.block_dir(problem, seed, test_root)
    geometry = pilot._read(folder / "geometry.json")
    _put_shared(folder, geometry["schedule"])
    design = geometry["initial_designs"][0]
    pilot._write_new(folder / "sequential/decision_129.json", {
        "arm": "sequential", "calls_before": 128,
        "selected_design": design, "selected_type": "repeat"})
    pilot._write_new(folder / "sequential/shadow_129.json", {
        "phase": "query", "arm": "sequential", "training_responses": 128,
        "selected_design": design})
    pilot._write_new(folder / "sequential/response_129.json", {
        "call": 129, "design": design, "response": [.1, .2, -.1],
        "response_stream": pilot.RESPONSE_STREAM, "physical_code": 1})
    with pytest.raises(ValueError, match="128 checkpoint missing"):
        pilot.run_continuations(test_root, stop=129, problem=problem,
                                geometry_seed=seed)
    assert not (folder / "shared/recommendation_128.json").exists()
