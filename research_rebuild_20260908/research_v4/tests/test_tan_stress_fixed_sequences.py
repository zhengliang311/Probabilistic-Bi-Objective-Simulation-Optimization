import json
from pathlib import Path
import shutil
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import run_tan_stress_fixed_sequences as runner


@pytest.fixture
def work_area():
    root = Path(__file__).resolve().parents[2] / "reviews"
    path = root / f"tmp_stress_runner_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        assert path.resolve().is_relative_to(root.resolve())
        shutil.rmtree(path)


def _source(work_area):
    source = work_area / "blind"
    source.mkdir()
    (source / "summary.json").write_text(json.dumps({
        "status": "paused_learning", "attempted": 257, "completed": 257,
        "validation_calls": 0, "phase_attempted": {"initialization": 128, "learning": 129}}),
        encoding="utf-8")
    (source / "protocol.json").write_text(json.dumps({
        "seed": 2026092713, "metadata": {"problem": "RZDT1"},
        "config": {"action_allocation_rule": "periodic_lcb_c16"}}), encoding="utf-8")
    designs = [(call % 101, 0, 0, 0, 0) for call in range(257)]
    with (source / "events.jsonl").open("w", encoding="utf-8") as stream:
        for index, design in enumerate(designs):
            phase = "initialization" if index < 128 else "learning"
            stream.write(json.dumps({"event": "decision", "phase": phase,
                                     "design": design, "replications": 1,
                                     "calls_before": index}) + "\n")
            stream.write(json.dumps({"event": "responses", "phase": phase,
                                     "design": design, "values": [[999., 999., 999.]],
                                     "attempted": index + 1, "completed": index + 1}) + "\n")
    manifest = work_area / "manifest.json"
    manifest.write_text(json.dumps({"pairs": [{"problem": "RZDT1", "seed": 2026092713,
                                                "blind": str(source), "feasible": "unused"}]}),
                        encoding="utf-8")
    return manifest, designs


def test_fixed_sequence_pilot_resume_and_existing_log_validation(work_area, monkeypatch):
    manifest, designs = _source(work_area)
    calls = []

    def fake_make_simulator(self, rng):
        def simulate(design):
            calls.append(tuple(design))
            return float(len(calls)), -2., -3.
        return simulate

    monkeypatch.setattr(runner.TanStressBenchmark, "make_simulator", fake_make_simulator)
    output = work_area / "new_responses"
    args = (manifest, output, "RZDT1", 2026092713, "heteroscedastic_gaussian")
    assert runner.run(*args, stop=136)["completed"] == 136
    assert runner.run(*args, stop=257)["completed"] == 257
    assert runner.run(*args, stop=257)["remaining"] == 0
    assert calls == designs
    rows = [json.loads(line) for line in (output / "responses.jsonl").read_text(
        encoding="utf-8").splitlines()]
    assert "source_rule" not in json.loads((output / "protocol.json").read_text(encoding="utf-8"))
    assert len(rows) == 257
    assert rows[0] == {"call": 1, "design": list(designs[0]), "response": [1., -2., -3.]}
    assert rows[135]["call"] == 136 and rows[136]["call"] == 137
    assert rows[-1]["response"] == [257., -2., -3.]
    assert not (output / "pending.json").exists()
    with pytest.raises(ValueError, match="another stress sequence"):
        runner.run(manifest, output, "RZDT1", 2026092713,
                   "heteroscedastic_skew", stop=257)
    rows[-1]["design"] = [100, 100, 100, 100, 100]
    (output / "responses.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="existing stress response log"):
        runner.run(*args, stop=257)
    assert len(calls) == 257


def test_feasible_source_has_separate_stream_and_requires_matching_old_rule(work_area,
                                                                              monkeypatch):
    manifest, designs = _source(work_area)
    feasible = work_area / "feasible"
    shutil.copytree(work_area / "blind", feasible)
    old_protocol = json.loads((feasible / "protocol.json").read_text(encoding="utf-8"))
    old_protocol["config"]["action_allocation_rule"] = "periodic_lcb_c16_feasible"
    (feasible / "protocol.json").write_text(json.dumps(old_protocol), encoding="utf-8")
    config = json.loads(manifest.read_text(encoding="utf-8"))
    config["pairs"][0]["feasible"] = str(feasible)
    manifest.write_text(json.dumps(config), encoding="utf-8")
    calls = []

    def fake_make_simulator(self, rng):
        def simulate(design):
            calls.append(tuple(design))
            return 1., 2., -3.
        return simulate

    monkeypatch.setattr(runner.TanStressBenchmark, "make_simulator", fake_make_simulator)
    output = work_area / "new_feasible_responses"
    result = runner.run(manifest, output, "RZDT1", 2026092713,
                        "heteroscedastic_skew", stop=1, source_rule="feasible")
    protocol = json.loads((output / "protocol.json").read_text(encoding="utf-8"))
    assert result["source_rule"] == protocol["source_rule"] == "feasible"
    assert protocol["seed_scheme"] == runner.FEASIBLE_SEED_SCHEME
    assert runner._seeded_rng("RZDT1", 2026092713, "heteroscedastic_skew", 1).bit_generator.state != (
        runner._seeded_rng("RZDT1", 2026092713, "heteroscedastic_skew", 1,
                           "feasible").bit_generator.state)
    assert calls == designs[:1]
    assert json.loads((output / "responses.jsonl").read_text(encoding="utf-8"))["response"] == [1., 2., -3.]
    old_protocol["config"]["action_allocation_rule"] = "periodic_lcb_c16"
    (feasible / "protocol.json").write_text(json.dumps(old_protocol), encoding="utf-8")
    with pytest.raises(ValueError, match="requested completed"):
        runner.run(manifest, work_area / "other_output", "RZDT1", 2026092713,
                   "heteroscedastic_skew", stop=1, source_rule="feasible")
    assert len(calls) == 1


def test_invalid_source_is_rejected_before_any_new_response(work_area, monkeypatch):
    manifest, _ = _source(work_area)
    source = work_area / "blind"
    events = (source / "events.jsonl").read_text(encoding="utf-8").splitlines()
    row = json.loads(events[1])
    row["values"] = [[1., 2.]]
    events[1] = json.dumps(row)
    (source / "events.jsonl").write_text("\n".join(events) + "\n", encoding="utf-8")
    monkeypatch.setattr(runner.TanStressBenchmark, "make_simulator",
                        lambda self, rng: pytest.fail("must not generate a new response"))
    with pytest.raises(ValueError, match="source response chronology"):
        runner.run(manifest, work_area / "new_responses", "RZDT1", 2026092713,
                   "heteroscedastic_gaussian", stop=136)


def test_new_response_stream_preserves_old_seed_and_cannot_resume_old_output(
        work_area, monkeypatch):
    manifest, _ = _source(work_area)
    fake_calls = []

    def fake_make_simulator(self, rng):
        def simulate(design):
            fake_calls.append(tuple(design))
            return 1., 2., -3.
        return simulate

    monkeypatch.setattr(runner.TanStressBenchmark, "make_simulator", fake_make_simulator)
    legacy_rng = runner._seeded_rng("RZDT1", 2026092713,
                                    "heteroscedastic_gaussian", 1)
    expected_rng = np.random.default_rng(np.random.SeedSequence(
        [20260927, 1, 2026092713, 1, 1]))
    assert legacy_rng.bit_generator.state == expected_rng.bit_generator.state
    assert legacy_rng.bit_generator.state != runner._seeded_rng(
        "RZDT1", 2026092713, "heteroscedastic_gaussian", 1,
        response_stream=20260928).bit_generator.state

    args = (manifest, work_area / "legacy", "RZDT1", 2026092713,
            "heteroscedastic_gaussian")
    runner.run(*args, stop=1)
    old_protocol = json.loads((args[1] / "protocol.json").read_text(encoding="utf-8"))
    assert old_protocol["seed_scheme"] == runner.SEED_SCHEME
    assert "response_stream" not in old_protocol
    with pytest.raises(ValueError, match="another stress sequence"):
        runner.run(*args, stop=1, response_stream=20260928)
    assert len(fake_calls) == 1

    fresh_output = work_area / "fresh"
    result = runner.run(manifest, fresh_output, "RZDT1", 2026092713,
                        "heteroscedastic_gaussian", stop=1,
                        response_stream=20260928)
    fresh_protocol = json.loads((fresh_output / "protocol.json").read_text(
        encoding="utf-8"))
    assert result["response_stream"] == fresh_protocol["response_stream"] == 20260928
    assert fresh_protocol["seed_scheme"].startswith("SeedSequence([20260928,")
    assert len(fake_calls) == 2
