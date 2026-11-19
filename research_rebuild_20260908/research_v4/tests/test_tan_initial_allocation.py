"""Contract checks for response-independent allocation and no-replay calls."""

from collections import Counter
from contextlib import contextmanager
from pathlib import Path
import shutil
from uuid import uuid4

import pytest

from research_v4.run_tan_initial_allocation import (
    ACTION_STREAM, GEOMETRY_STREAM, RESPONSE_STREAM, _action_seed, _geometry,
    _run_scheduled, _selected_blocks, prepare_all,
)


@contextmanager
def _workspace_test_dir():
    root = Path(__file__).resolve().parents[2] / "outputs"
    path = root / f"_v49_contract_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        target = path.resolve()
        if root.resolve() not in target.parents:
            raise ValueError("test directory is outside the project output root")
        shutil.rmtree(target)


def test_saved_geometry_has_exact_nested_allocation():
    geometry = _geometry("RZDT5", 2026100413)
    bank = [tuple(point) for point in geometry["bank"]]
    common = set(map(tuple, geometry["common"]))
    b_new = set(map(tuple, geometry["B_new"]))
    c_new = set(map(tuple, geometry["C_new"]))
    assert len(bank) == len(set(bank)) == 4096
    assert len(common) == len(b_new) == len(c_new) == 16
    assert not (common & b_new or common & c_new or b_new & c_new)
    panel = set(map(tuple, geometry["panel"]))
    assert len(panel) == 256
    assert not panel & (common | b_new | c_new)
    assert geometry["shared_schedule"] == geometry["initial_schedules"]["A"][:64]
    for arm in ("A", "B", "C"):
        schedule = [tuple(point) for point in geometry["initial_schedules"][arm]]
        expected = common if arm == "A" else common | (b_new if arm == "B" else c_new)
        assert len(schedule) == 128
        assert set(schedule) == expected
        assert set(Counter(schedule).values()) == ({8} if arm == "A" else {4})
    assert len({ACTION_STREAM, GEOMETRY_STREAM, RESPONSE_STREAM}) == 3
    assert len({_action_seed(2026100413, arm) for arm in ("A", "B", "C")}) == 3


def test_block_selection_requires_exact_pair():
    assert _selected_blocks("RZDT2", 2026100414) == (("RZDT2", 2026100414),)
    assert len(_selected_blocks()) == 6
    with pytest.raises(ValueError):
        _selected_blocks("RZDT2")
    with pytest.raises(ValueError):
        _selected_blocks("RZDT2", 2026100415)
    with _workspace_test_dir() as test_dir:
        saved = prepare_all(test_dir, problem="RZDT2", geometry_seed=2026100414)
        assert saved["blocks"] == 1 and saved["new_physical_calls"] == 0
        assert [folder.name for folder in test_dir.iterdir()] == ["RZDT2_2026100414"]


def test_failed_physical_attempt_is_never_replayed():
    class FailingBenchmark:
        def __init__(self):
            self.calls = 0

        def make_simulator(self, _rng):
            def simulate(_design):
                self.calls += 1
                raise RuntimeError("simulator failed")
            return simulate

    with _workspace_test_dir() as test_dir:
        benchmark = FailingBenchmark()
        folder = test_dir / "shared"
        schedule = [[0, 0, 0, 0, 0]]
        with pytest.raises(RuntimeError, match="simulator failed"):
            _run_scheduled(folder, benchmark, "RZDT1", 2026100413, 0,
                           schedule, 1, 1)
        assert (folder / "pending_1.json").exists()
        with pytest.raises(RuntimeError, match="unresolved physical attempt"):
            _run_scheduled(folder, benchmark, "RZDT1", 2026100413, 0,
                           schedule, 1, 1)
        assert benchmark.calls == 1


def test_initialization_jsonl_advances_and_resumes():
    class Benchmark:
        def __init__(self):
            self.calls = 0

        def make_simulator(self, _rng):
            def simulate(_design):
                self.calls += 1
                return (1., 2., -1.)
            return simulate

    with _workspace_test_dir() as test_dir:
        benchmark = Benchmark()
        schedule = [[0, 0, 0, 0, 0], [1, 0, 0, 0, 0]]
        folder = test_dir / "shared"
        assert len(_run_scheduled(folder, benchmark, "RZDT1", 2026100413,
                                  0, schedule, 1, 1)) == 1
        assert len(_run_scheduled(folder, benchmark, "RZDT1", 2026100413,
                                  0, schedule, 1, 2)) == 2
        assert len(_run_scheduled(folder, benchmark, "RZDT1", 2026100413,
                                  0, schedule, 1, 2)) == 2
        assert benchmark.calls == 2
