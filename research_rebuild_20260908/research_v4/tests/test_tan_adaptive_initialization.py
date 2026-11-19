import json
from pathlib import Path
import shutil
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import run_tan_adaptive_initialization as runner


@pytest.fixture
def work_area():
    root = Path(__file__).resolve().parents[2] / "reviews"
    path = root / f"tmp_adaptive_initialization_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        assert path.resolve().is_relative_to(root.resolve())
        shutil.rmtree(path)


def _source(work_area):
    source = work_area / "source"
    source.mkdir()
    (source / "protocol.json").write_text(json.dumps({
        "seed": 2026092713, "metadata": {"problem": "RZDT1"},
        "config": {"initial_designs": 16, "initial_replications": 8,
                   "action_allocation_rule": "periodic_lcb_c16_feasible"}}),
        encoding="utf-8")
    (source / "summary.json").write_text(json.dumps({
        "phase_attempted": {"initialization": 128, "learning": 1}}),
        encoding="utf-8")
    designs = [(first, 0, 0, 0, 0) for first in range(16) for _ in range(8)]
    with (source / "events.jsonl").open("w", encoding="utf-8") as stream:
        for index, design in enumerate(designs):
            stream.write(json.dumps({"event": "decision", "phase": "initialization",
                                     "design": design, "replications": 1,
                                     "calls_before": index}) + "\n")
            # The source response must remain uninterpreted by extraction.
            stream.write("old response is deliberately not JSON\n")
        stream.write("future learning material must not be read\n")
    manifest = work_area / "manifest.json"
    manifest.write_text(json.dumps({"pairs": [{
        "problem": "RZDT1", "seed": 2026092713,
        "feasible": str(source)}]}), encoding="utf-8")
    return manifest, designs


def test_initial_schedule_precedes_fresh_full_responses_and_resumes(work_area,
                                                                    monkeypatch):
    manifest, designs = _source(work_area)
    output = work_area / "new"
    calls = []

    def fake_make_simulator(self, rng):
        def simulate(design):
            assert (output / "initial_designs.json").exists()
            pending = json.loads((output / "pending.json").read_text(encoding="utf-8"))
            assert pending == {"call": len(calls) + 1, "design": list(design)}
            calls.append(tuple(design))
            return 1., 2., -3.
        return simulate

    monkeypatch.setattr(runner.TanStressBenchmark, "make_simulator",
                        fake_make_simulator)
    assert runner.run_initialization(manifest, output, "RZDT1", 2026092713,
                                     stop=2)["completed"] == 2
    assert runner.run_initialization(manifest, output, "RZDT1", 2026092713,
                                     stop=128)["completed"] == 128
    assert runner.run_initialization(manifest, output, "RZDT1", 2026092713,
                                     stop=128)["completed"] == 128
    assert calls == designs
    assert not (output / "pending.json").exists()
    rows = [json.loads(line) for line in (output / "responses.jsonl").read_text(
        encoding="utf-8").splitlines()]
    assert len(rows) == 128
    assert rows[0] == {"call": 1, "design": list(designs[0]),
                       "response": [1., 2., -3.]}
    assert rows[-1]["call"] == 128
    protocol = json.loads((output / "protocol.json").read_text(encoding="utf-8"))
    assert protocol["policy_codes"] == {"shared": 0, "B": 1, "G0": 2}
    assert protocol["response_stream"] == 20260930
    expected = np.random.default_rng(np.random.SeedSequence(
        [20260930, 1, 2026092713, 0, 1]))
    actual = runner.seeded_response_rng(20260930, "RZDT1", 2026092713, 0, 1)
    assert actual.bit_generator.state == expected.bit_generator.state
    assert actual.bit_generator.state != runner.seeded_response_rng(
        20260930, "RZDT1", 2026092713, 1, 1).bit_generator.state


def test_failed_call_is_charged_and_not_silently_repeated(work_area, monkeypatch):
    manifest, _ = _source(work_area)
    output = work_area / "failed"
    calls = []

    def fake_make_simulator(self, rng):
        def simulate(design):
            calls.append(tuple(design))
            if len(calls) == 2:
                raise RuntimeError("physical response unavailable")
            return 1., 2., 3.
        return simulate

    monkeypatch.setattr(runner.TanStressBenchmark, "make_simulator",
                        fake_make_simulator)
    with pytest.raises(RuntimeError, match="physical response unavailable"):
        runner.run_initialization(manifest, output, "RZDT1", 2026092713,
                                  stop=3)
    assert json.loads((output / "pending.json").read_text(encoding="utf-8"))[
        "call"] == 2
    assert json.loads((output / "failure.json").read_text(encoding="utf-8")) == {
        "attempted": 2, "completed": 1,
        "error": "RuntimeError('physical response unavailable')"}
    with pytest.raises(RuntimeError, match="unresolved physical attempt"):
        runner.run_initialization(manifest, output, "RZDT1", 2026092713,
                                  stop=3)
    assert len(calls) == 2
