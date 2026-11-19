import json
from pathlib import Path
import shutil
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import run_tan_tail_shape_fixed_sequences as runner


@pytest.fixture
def work_area():
    root = Path(__file__).resolve().parents[2] / "reviews"
    path = root / f"tmp_tail_shape_runner_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        assert path.resolve().is_relative_to(root.resolve())
        shutil.rmtree(path)


def _feasible_source(work_area):
    source = work_area / "feasible"
    source.mkdir()
    (source / "summary.json").write_text(json.dumps({
        "status": "paused_learning", "attempted": 257, "completed": 257,
        "validation_calls": 0,
        "phase_attempted": {"initialization": 128, "learning": 129}}),
        encoding="utf-8")
    (source / "protocol.json").write_text(json.dumps({
        "seed": 2026092713, "metadata": {"problem": "RZDT1"},
        "config": {"action_allocation_rule": "periodic_lcb_c16_feasible"}}),
        encoding="utf-8")
    designs = [(index % 16, index % 5, 0, 0, 0) for index in range(257)]
    with (source / "events.jsonl").open("w", encoding="utf-8") as stream:
        for index, design in enumerate(designs):
            phase = "initialization" if index < 128 else "learning"
            stream.write(json.dumps({"event": "decision", "phase": phase,
                                     "design": design, "replications": 1,
                                     "calls_before": index}) + "\n")
            stream.write(json.dumps({"event": "responses", "phase": phase,
                                     "design": design, "values": [[1., 2., 3.]],
                                     "attempted": index + 1,
                                     "completed": index + 1}) + "\n")
    manifest = work_area / "manifest.json"
    manifest.write_text(json.dumps({"pairs": [{
        "problem": "RZDT1", "seed": 2026092713,
        "blind": "unused", "feasible": str(source)}]}), encoding="utf-8")
    return manifest, designs


def test_seed_stream_matches_fixed_entropy_and_real_manifest_has_six_paths():
    expected = np.random.default_rng(np.random.SeedSequence(
        [20260928, 5, 2026092714, 3, 137]))
    actual = runner._seeded_rng("RZDT5", 2026092714, 137)
    assert actual.bit_generator.state == expected.bit_generator.state
    assert runner.arms() == (("RZDT1", 2026092713), ("RZDT1", 2026092714),
                             ("RZDT2", 2026092713), ("RZDT2", 2026092714),
                             ("RZDT5", 2026092713), ("RZDT5", 2026092714))


def test_136_call_pilot_resumes_to_257_without_duplicate_responses(work_area,
                                                                     monkeypatch):
    manifest, designs = _feasible_source(work_area)
    calls = []

    def fake_make_simulator(self, rng):
        def simulate(design):
            calls.append(tuple(design))
            return float(len(calls)), 2., -3.
        return simulate

    monkeypatch.setattr(runner.TanTailShapeBenchmark, "make_simulator",
                        fake_make_simulator)
    output = work_area / "new_tail_shape_arm"
    args = (manifest, output, "RZDT1", 2026092713)
    assert runner.run(*args, stop=136)["remaining"] == 121
    assert runner.run(*args, stop=257)["completed"] == 257
    assert runner.run(*args, stop=257)["remaining"] == 0
    assert calls == designs
    rows = [json.loads(line) for line in (output / "responses.jsonl").read_text(
        encoding="utf-8").splitlines()]
    assert len(rows) == 257
    assert rows[135]["call"] == 136 and rows[136]["call"] == 137
    assert rows[-1] == {"call": 257, "design": list(designs[-1]),
                        "response": [257., 2., -3.]}
    assert not (output / "pending.json").exists()
    protocol = json.loads((output / "protocol.json").read_text(encoding="utf-8"))
    assert protocol["source_rule"] == "feasible"
    assert protocol["regime"] == runner.REGIME
    assert protocol["seed_scheme"] == runner.SEED_SCHEME

    rows[-1]["design"] = [100, 100, 100, 100, 100]
    (output / "responses.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="existing stress response log"):
        runner.run(*args, stop=257)
    assert len(calls) == 257


def test_wrong_source_rule_is_rejected_before_new_response(work_area, monkeypatch):
    manifest, _ = _feasible_source(work_area)
    source = work_area / "feasible"
    protocol = json.loads((source / "protocol.json").read_text(encoding="utf-8"))
    protocol["config"]["action_allocation_rule"] = "periodic_lcb_c16"
    (source / "protocol.json").write_text(json.dumps(protocol), encoding="utf-8")
    monkeypatch.setattr(runner.TanTailShapeBenchmark, "make_simulator",
                        lambda self, rng: pytest.fail("must not generate a response"))
    with pytest.raises(ValueError, match="requested completed"):
        runner.run(manifest, work_area / "new_tail_shape_arm", "RZDT1",
                   2026092713, stop=1)
