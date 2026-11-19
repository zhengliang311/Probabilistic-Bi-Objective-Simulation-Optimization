import json
from pathlib import Path
import shutil
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import run_tan_tail_shape_standardized_fixed_sequences as runner


@pytest.fixture
def work_area():
    root = Path(__file__).resolve().parents[2] / "reviews"
    path = root / f"tmp_standardized_runner_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        assert path.resolve().is_relative_to(root.resolve())
        shutil.rmtree(path)


def test_independent_stream_and_six_prespecified_feasible_arms():
    expected = np.random.default_rng(np.random.SeedSequence(
        [20260928, 5, 2026092714, 4, 137]))
    assert runner._seeded_rng("RZDT5", 2026092714, 137).bit_generator.state == (
        expected.bit_generator.state)
    assert runner.arms() == (("RZDT1", 2026092713), ("RZDT1", 2026092714),
                             ("RZDT2", 2026092713), ("RZDT2", 2026092714),
                             ("RZDT5", 2026092713), ("RZDT5", 2026092714))
    assert runner.OUTPUT_ROOT != runner.ROOT / "outputs/tan_tail_shape_fixed_20260928"


def test_136_pilot_resumes_to_257_without_repeating_mock_responses(work_area,
                                                                    monkeypatch):
    source = work_area / "old_feasible"
    source.mkdir()
    designs = tuple((index % 16, 0, 0, 0, 0) for index in range(257))
    calls = []

    def fake_source(manifest, problem, seed, source_rule):
        assert (problem, seed, source_rule) == ("RZDT1", 2026092713, "feasible")
        return source

    def fake_designs(path, problem, seed, domain, source_rule):
        assert path == source and source_rule == "feasible"
        return designs

    def fake_make_simulator(self, rng):
        def simulate(design):
            calls.append(tuple(design))
            return float(len(calls)), 2., -3.
        return simulate

    monkeypatch.setattr(runner, "_source_from_manifest", fake_source)
    monkeypatch.setattr(runner, "_fixed_designs", fake_designs)
    monkeypatch.setattr(runner.TanTailShapeStandardizedBenchmark,
                        "make_simulator", fake_make_simulator)
    output = work_area / "new_standardized_arm"
    args = (work_area / "manifest.json", output, "RZDT1", 2026092713)
    assert runner.run(*args, stop=136)["remaining"] == 121
    assert runner.run(*args, stop=257)["completed"] == 257
    assert runner.run(*args, stop=257)["remaining"] == 0
    assert calls == list(designs)
    rows = [json.loads(line) for line in (output / "responses.jsonl").read_text(
        encoding="utf-8").splitlines()]
    assert len(rows) == 257
    assert rows[135]["call"] == 136 and rows[136]["call"] == 137
    assert rows[-1]["response"] == [257., 2., -3.]
    assert not (output / "pending.json").exists()
    protocol = json.loads((output / "protocol.json").read_text(encoding="utf-8"))
    assert protocol["regime"] == runner.REGIME
    assert protocol["source_rule"] == "feasible"
    assert protocol["seed_scheme"] == runner.SEED_SCHEME
    rows[-1]["design"] = [100, 100, 100, 100, 100]
    (output / "responses.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="existing stress response log"):
        runner.run(*args, stop=257)
    assert len(calls) == 257
