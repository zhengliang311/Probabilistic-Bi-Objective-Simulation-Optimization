"""Full-budget terminal endpoint, independent streams and physical-call checks."""

import shutil
from uuid import uuid4

import numpy as np
import pytest

from research_v4 import run_tan_v422_full_budget as search
from research_v4 import validate_tan_v422_full_budget as subject


ITEM = {"problem": "RZDT1", "geometry_seed": 2026100423, "policy": "G0"}
DESIGN = (0, 0, 0, 0, 0)


@pytest.fixture
def test_root():
    output = subject.ROOT / "outputs"
    path = output / f"_v422_validation_contract_{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        if output.resolve() not in path.resolve().parents:
            raise ValueError("test cleanup escaped outputs")
        shutil.rmtree(path)


def test_unfinished_full_search_refuses_validation_before_simulator(test_root, monkeypatch):
    def forbidden(*_args, **_kwargs):
        pytest.fail("terminal response requested before all full-budget searches finished")
    monkeypatch.setattr(subject, "_validate_design", forbidden)
    for command in (subject.prepare, subject.run):
        with pytest.raises((FileNotFoundError, ValueError)):
            command(test_root)
    assert not (test_root / "validation_protocol.json").exists()


def test_reads_4096_recommendations_only_after_global_search_check(test_root, monkeypatch):
    checked = []
    monkeypatch.setattr(search, "preflight_completed_search", lambda path: checked.append(path))
    for problem in subject.PROBLEMS:
        for seed in subject.SEEDS:
            folder = test_root / f"{problem}_{seed}"
            subject._write_new(folder / "protocol.json", {
                "validation_stream": 20261206, "reference": [1.2, 1.2]})
            for policy in subject.POLICIES:
                subject._write_new(folder / policy / "recommendation_4096.json", {
                    "checkpoint": 4096, "training_responses": 4096,
                    "recommended_designs": [[0, 0, 0, 0, 0]],
                    "nominal_validation_replications": 512,
                    "validation_cutoff_used_in_working_rule": 13})
    result = subject.prepare(test_root)
    assert checked == [test_root]
    assert result == {"arms": 12, "recommended_designs": 12, "new_physical_calls": 0}
    protocol = subject._read(test_root / "validation_protocol.json")
    assert protocol["planned_search_calls"] == 48384
    assert protocol["planned_validation_calls_upper"] == 49152
    assert protocol["planned_total_calls_upper"] == 97536
    assert protocol["family_error_scope"] == "one terminal set with at most eight designs in one search arm"
    assert not list(test_root.glob("*/G*/validation/responses_*.jsonl"))


def test_validation_rng_is_independent_of_search_and_other_policy():
    assert subject.CUTOFF == 13
    first = subject.validation_rng("RZDT1", 2026100423, "G0", DESIGN, 1).normal(size=6)
    np.testing.assert_array_equal(first, subject.validation_rng(
        "RZDT1", 2026100423, "G0", DESIGN, 1).normal(size=6))
    alternatives = [subject.validation_rng("RZDT1", 2026100423, "G1", DESIGN, 1).normal(size=6),
                    subject.validation_rng("RZDT1", 2026100423, "G0", DESIGN, 2).normal(size=6),
                    search.response_rng("RZDT1", 2026100423, 1, 1, DESIGN).normal(size=6)]
    assert all(not np.array_equal(first, sample) for sample in alternatives)


def test_fake_full_vectors_success_and_failed_attempts_are_not_repeated(test_root):
    calls = []
    def factory(_problem, _rng):
        def simulate(design):
            calls.append(design)
            return len(calls), 2 * len(calls), (-1.) ** len(calls)
        return simulate
    folder = test_root / "success"
    result = subject._validate_design(folder, ITEM, 0, DESIGN,
                                      replications=4, cutoff=2, simulator_factory=factory)
    assert result["completed_physical_calls"] == result["attempted_physical_calls"] == 4
    assert result["violations"] == 2 and result["accepted"]
    assert all(len(row["response"]) == 3 for row in subject._responses(folder / "responses_0.jsonl"))
    assert subject._validate_design(folder, ITEM, 0, DESIGN,
                                    replications=4, cutoff=2, simulator_factory=factory) == result
    assert len(calls) == 4
    failed_calls = []
    def failing(_problem, _rng):
        def simulate(design):
            failed_calls.append(design)
            raise RuntimeError("fixture physical failure")
        return simulate
    folder = test_root / "failure"
    with pytest.raises(RuntimeError, match="fixture physical failure"):
        subject._validate_design(folder, ITEM, 0, DESIGN,
                                 replications=4, cutoff=2, simulator_factory=failing)
    assert subject._read(folder / "pending_0.json")["replication"] == 1
    assert subject._read(folder / "failure_0.json")["replication"] == 1
    with pytest.raises(RuntimeError, match="will not be repeated"):
        subject._validate_design(folder, ITEM, 0, DESIGN,
                                 replications=4, cutoff=2, simulator_factory=failing)
    assert len(failed_calls) == 1
